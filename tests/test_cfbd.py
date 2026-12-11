"""Test the CFBD client budget guard, the raw-file cache, and the adapter.

Every fixture here is hand-made. No test uses a real CFBD response or a real key.
"""

import json
from collections.abc import Mapping
from typing import Any

import pandas as pd
import pandera.errors
import pytest
from typer.testing import CliRunner
from upath import UPath

from bowlmania import schema, storage, tables
from bowlmania.cli import app
from bowlmania.sources.cfbd import (
    DEFAULT_MIN_INTERVAL_SECONDS,
    CallBudgetError,
    CallSpacing,
    CfbdAdapter,
    CfbdClient,
    CfbdError,
    RateLimitError,
)
from bowlmania.sources.http import Response

SEASON = 2024
RAW = f"raw/cfbd/{SEASON}"


def _game(game_id: int, home: str, away: str, **changes: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "id": game_id,
        "season": SEASON,
        "startDate": "2024-12-28T20:00:00.000Z",
        "completed": True,
        "neutralSite": True,
        "homeTeam": home,
        "homeClassification": "fbs",
        "homePoints": 31,
        "awayTeam": away,
        "awayClassification": "fbs",
        "awayPoints": 24,
        "notes": f"{home} Bowl",
        "playoff": None,
    }
    row.update(changes)
    return row


GAMES = [
    _game(1, "Alpha", "Bravo"),
    _game(2, "Charlie", "Delta", playoff={"round": "quarterfinal"}),
    _game(3, "Echo", "Foxtrot", completed=False, homePoints=None, awayPoints=None),
    _game(4, "Golf", "Small School", awayClassification="fcs"),
    _game(5, "Tiny", "Small School", homeClassification="fcs", awayClassification="fcs"),
]
LINES = [
    {
        "id": 1,
        "lines": [
            {
                "provider": "Book A",
                "spread": -3.5,
                "spreadOpen": -3,
                "overUnder": 51.5,
                "overUnderOpen": None,
                "homeMoneyline": -160,
                "awayMoneyline": 140,
            },
            {
                "provider": "Book B",
                "spread": -4,
                "spreadOpen": None,
                "overUnder": 52,
                "overUnderOpen": 50,
                "homeMoneyline": None,
                "awayMoneyline": None,
            },
        ],
    },
    {"id": 4, "lines": [{"provider": "Book A", "spread": -20, "overUnder": 60}]},
]
RATINGS: dict[str, list[dict[str, Any]]] = {
    "ratings_sp.json": [
        {"team": "Alpha", "rating": 10.5},
        {"team": "nationalAverages", "rating": 0.5},
    ],
    "ratings_fpi.json": [{"team": "Alpha", "fpi": 8.25}],
    "ratings_srs.json": [
        {"team": "Alpha", "conference": None, "rating": 7.0},
        {"team": "Alpha", "conference": "Big", "rating": 7.0},
    ],
    "ratings_elo_regular.json": [{"team": "Alpha", "elo": 1800}],
}
FILES: dict[str, list[dict[str, Any]]] = {
    "games_postseason.json": GAMES,
    "lines_postseason.json": LINES,
    **RATINGS,
}
PATH_TO_FILE = {
    "/games": "games_postseason.json",
    "/lines": "lines_postseason.json",
    "/ratings/sp": "ratings_sp.json",
    "/ratings/fpi": "ratings_fpi.json",
    "/ratings/srs": "ratings_srs.json",
    "/ratings/elo": "ratings_elo_regular.json",
}


INFO_URL = "https://api.collegefootballdata.com/info"


class FakeTransport:
    """Answer ``/info`` with INFO, answer each data request from FILES, and record each URL."""

    def __init__(
        self,
        remaining: list[str | None] | None = None,
        files: Mapping[str, list[dict[str, Any]]] = FILES,
        status: int = 200,
        info: bytes = b'{"remainingCalls": 900}',
        info_status: int = 200,
    ) -> None:
        self.all_urls: list[str] = []
        self.urls: list[str] = []
        self.headers: list[Mapping[str, str]] = []
        self._remaining = remaining or []
        self._files = files
        self._status = status
        self._info = info
        self._info_status = info_status

    def __call__(self, url: str, headers: Mapping[str, str]) -> Response:
        self.all_urls.append(url)
        if url == INFO_URL:
            return Response(status=self._info_status, body=self._info, headers={})
        self.urls.append(url)
        self.headers.append(headers)
        path = url.removeprefix("https://api.collegefootballdata.com").split("?")[0]
        index = len(self.urls) - 1
        value = self._remaining[index] if index < len(self._remaining) else "900"
        response_headers = {} if value is None else {"x-calllimit-remaining": value}
        body = json.dumps(self._files.get(PATH_TO_FILE[path], [])).encode()
        return Response(status=self._status, body=body, headers=response_headers)


class FakeClock:
    """Give a fake time, and record each wait. A wait moves the time forward."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.waits: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        self.now += seconds


def _spacing(clock: FakeClock, min_interval: float = DEFAULT_MIN_INTERVAL_SECONDS) -> CallSpacing:
    return CallSpacing(min_interval=min_interval, clock=clock.clock, sleep=clock.sleep)


def _client(transport: FakeTransport, **limits: int) -> CfbdClient:
    return CfbdClient("test-key", transport=transport, spacing=_spacing(FakeClock()), **limits)


def _timed_client(transport: FakeTransport, clock: FakeClock) -> CfbdClient:
    return CfbdClient("test-key", transport=transport, spacing=_spacing(clock))


def _adapter(transport: FakeTransport, *, refresh: bool = False, **limits: int) -> CfbdAdapter:
    client = _client(transport, **limits)
    return CfbdAdapter(refresh=refresh, client_factory=lambda: client)


def _write_raw(files: Mapping[str, list[dict[str, Any]]] = FILES) -> None:
    for name, rows in files.items():
        storage.write_file(f"{RAW}/{name}", json.dumps(rows).encode())


# Budget guard


def test_client_sends_the_key_as_a_bearer_token() -> None:
    transport = FakeTransport()
    _client(transport).get("/games", {"year": SEASON})
    assert transport.headers[0]["Authorization"] == "Bearer test-key"
    assert transport.urls == ["https://api.collegefootballdata.com/games?year=2024"]


def test_floor_refuses_the_next_call_and_makes_no_call() -> None:
    transport = FakeTransport(remaining=["99"])
    client = _client(transport, min_remaining=100)
    client.get("/games", {"year": SEASON})
    with pytest.raises(CallBudgetError, match="99 calls left"):
        client.get("/lines", {"year": SEASON})
    assert len(transport.urls) == 1


def test_floor_allows_a_call_at_the_floor() -> None:
    transport = FakeTransport(remaining=["100", "100"])
    client = _client(transport, min_remaining=100)
    client.get("/games", {"year": SEASON})
    client.get("/lines", {"year": SEASON})
    assert len(transport.urls) == 2


def test_cap_refuses_the_call_after_the_cap_and_makes_no_call() -> None:
    transport = FakeTransport()
    client = _client(transport, max_calls=3)
    client.get("/games", {"year": SEASON})
    client.get("/lines", {"year": SEASON})
    with pytest.raises(CallBudgetError, match="cap is 3"):
        client.get("/ratings/sp", {"year": SEASON})
    # The /info call counts against the cap.
    assert transport.all_urls == [INFO_URL, *transport.urls]
    assert len(transport.urls) == 2


def test_cap_of_zero_makes_no_call() -> None:
    transport = FakeTransport()
    with pytest.raises(CallBudgetError):
        _client(transport, max_calls=0).get("/games", {"year": SEASON})
    assert transport.all_urls == []


def test_cap_of_one_makes_only_the_info_call() -> None:
    transport = FakeTransport()
    with pytest.raises(CallBudgetError, match="cap is 1"):
        _client(transport, max_calls=1).get("/games", {"year": SEASON})
    assert transport.all_urls == [INFO_URL]


def test_floor_guards_the_first_call_of_a_run() -> None:
    # The reviewer's input: CFBD reports 50 calls left, and the floor is 100.
    transport = FakeTransport(info=b'{"remainingCalls": 50}')
    with pytest.raises(CallBudgetError, match="50 calls left"):
        _client(transport, min_remaining=100).get("/games", {"year": SEASON})
    assert transport.urls == []


def test_many_runs_below_the_floor_make_no_data_call() -> None:
    transport = FakeTransport(info=b'{"remainingCalls": 50}')
    for _ in range(27):
        with pytest.raises(CallBudgetError):
            _client(transport, min_remaining=100).get("/games", {"year": SEASON})
    assert transport.urls == []


@pytest.mark.parametrize(
    ("info", "status"),
    [
        (b'{"remainingCalls": 900}', 500),
        (b"not json", 200),
        (b"[]", 200),
        (b"{}", 200),
        (b'{"remainingCalls": null}', 200),
        (b'{"remainingCalls": "900"}', 200),
        (b'{"remainingCalls": true}', 200),
        (b'{"remainingCalls": -1}', 200),
        (b'{"remainingCalls": 900.5}', 200),
    ],
)
def test_bad_info_makes_no_data_call(info: bytes, status: int) -> None:
    transport = FakeTransport(info=info, info_status=status)
    client = _client(transport)
    for _ in range(2):
        with pytest.raises(CallBudgetError, match="/info"):
            client.get("/games", {"year": SEASON})
    assert transport.all_urls == [INFO_URL]


def test_info_is_called_once_for_each_client() -> None:
    transport = FakeTransport()
    client = _client(transport)
    client.get("/games", {"year": SEASON})
    client.get("/lines", {"year": SEASON})
    assert transport.all_urls.count(INFO_URL) == 1


@pytest.mark.parametrize("value", [None, "", "many", "-5"])
def test_missing_or_bad_remaining_header_refuses_the_next_call(value: str | None) -> None:
    transport = FakeTransport(remaining=[value])
    client = _client(transport)
    client.get("/games", {"year": SEASON})
    with pytest.raises(CallBudgetError, match="not known"):
        client.get("/lines", {"year": SEASON})
    assert len(transport.urls) == 1


def test_error_status_counts_as_a_call_and_raises() -> None:
    transport = FakeTransport(status=500)
    client = _client(transport, max_calls=2)
    with pytest.raises(CfbdError, match="status 500"):
        client.get("/games", {"year": SEASON})
    with pytest.raises(CallBudgetError):
        client.get("/games", {"year": SEASON})
    assert len(transport.urls) == 1


@pytest.mark.parametrize(("floor", "cap"), [(-1, 10), (10, -1)])
def test_negative_limits_fail(floor: int, cap: int) -> None:
    with pytest.raises(ValueError, match="0 or more"):
        CfbdClient("k", min_remaining=floor, max_calls=cap)


def test_empty_key_fails() -> None:
    with pytest.raises(ValueError, match="empty"):
        CfbdClient("  ")


def test_from_env_needs_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(CfbdError, match="CFBD_API_KEY"):
        CfbdClient.from_env()
    monkeypatch.setenv("CFBD_API_KEY", "  ")
    with pytest.raises(CfbdError, match="CFBD_API_KEY"):
        CfbdClient.from_env()
    monkeypatch.setenv("CFBD_API_KEY", "env-key")
    assert isinstance(CfbdClient.from_env(), CfbdClient)


# Call spacing


class TimedTransport(FakeTransport):
    """Record the fake time of each call, and give status 429 from the call at ``limit_at``."""

    def __init__(
        self, clock: FakeClock, limit_at: int | None = None, retry_after: str | None = None
    ) -> None:
        super().__init__()
        self.times: list[float] = []
        self._clock = clock
        self._limit_at = limit_at
        self._retry_after = retry_after

    def __call__(self, url: str, headers: Mapping[str, str]) -> Response:
        self.times.append(self._clock.now)
        if self._limit_at is not None and len(self.times) - 1 >= self._limit_at:
            self.all_urls.append(url)
            extra = {} if self._retry_after is None else {"retry-after": self._retry_after}
            return Response(status=429, body=b"", headers=extra)
        return super().__call__(url, headers)


def test_default_interval_is_two_seconds() -> None:
    assert DEFAULT_MIN_INTERVAL_SECONDS == 2.0
    assert CfbdClient("k").spacing.min_interval == DEFAULT_MIN_INTERVAL_SECONDS


def test_first_call_has_no_wait() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock)
    _timed_client(transport, clock).get("/games", {"year": SEASON})
    assert transport.times[0] == 1000.0
    assert clock.waits == [DEFAULT_MIN_INTERVAL_SECONDS]


def test_calls_start_at_least_the_interval_apart() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock)
    client = _timed_client(transport, clock)
    for path in ("/games", "/lines", "/ratings/sp"):
        client.get(path, {"year": SEASON})
    gaps = [b - a for a, b in zip(transport.times, transport.times[1:], strict=False)]
    assert gaps == [DEFAULT_MIN_INTERVAL_SECONDS] * 3


def test_wait_counts_the_time_that_already_passed() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock)
    client = _timed_client(transport, clock)
    client.get("/games", {"year": SEASON})
    clock.now += 0.5
    client.get("/lines", {"year": SEASON})
    assert clock.waits == [2.0, 1.5]
    clock.now += 5.0
    client.get("/ratings/sp", {"year": SEASON})
    assert clock.waits == [2.0, 1.5]


def test_interval_is_a_setting() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock)
    client = CfbdClient("k", transport=transport, spacing=_spacing(clock, 0.25))
    client.get("/games", {"year": SEASON})
    assert clock.waits == [0.25]


def test_negative_interval_fails() -> None:
    with pytest.raises(ValueError, match="interval"):
        CfbdClient("k", spacing=CallSpacing(min_interval=-1.0))


def test_rate_limit_error_names_the_endpoint_calls_and_retry_after() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock, limit_at=2, retry_after="600")
    client = _timed_client(transport, clock)
    client.get("/games", {"year": SEASON})
    with pytest.raises(RateLimitError) as caught:
        client.get("/ratings/fpi", {"year": 2007})
    text = str(caught.value)
    assert "status 429" in text
    assert "endpoint /ratings/fpi" in text
    assert "made 3 calls" in text
    assert "Retry-After value is '600'" in text
    assert len(transport.times) == 3


def test_rate_limit_error_without_retry_after() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock, limit_at=1)
    with pytest.raises(RateLimitError) as caught:
        _timed_client(transport, clock).get("/games", {"year": SEASON})
    text = str(caught.value)
    assert "endpoint /games" in text
    assert "made 2 calls" in text
    assert "no Retry-After header" in text


def test_rate_limit_on_info_stops_with_the_same_error() -> None:
    clock = FakeClock()
    transport = TimedTransport(clock, limit_at=0)
    with pytest.raises(RateLimitError, match="endpoint /info"):
        _timed_client(transport, clock).get("/games", {"year": SEASON})
    assert len(transport.times) == 1


def test_rate_limit_keeps_the_saved_files_and_stops_the_cli(
    data_root: UPath, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = FakeClock()
    transport = TimedTransport(clock, limit_at=3, retry_after="30")
    monkeypatch.setattr(CfbdClient, "from_env", lambda: _timed_client(transport, clock))
    result = CliRunner().invoke(app, ["ingest", "--season", str(SEASON), "--download-only"])
    assert result.exit_code == 1
    assert "status 429" in result.output
    assert "endpoint /ratings/sp" in result.output
    assert "API calls used: 4," in result.output
    assert len(transport.times) == 4
    assert storage.file_exists(f"{RAW}/games_postseason.json")
    assert storage.file_exists(f"{RAW}/lines_postseason.json")
    assert not storage.file_exists(f"{RAW}/ratings_sp.json")


# Cache


def test_fetch_writes_each_raw_file(data_root: UPath) -> None:
    transport = FakeTransport()
    _adapter(transport).fetch(SEASON)
    assert len(transport.urls) == 6
    assert "seasonType=postseason" in transport.urls[0]
    assert "seasonType=regular" in transport.urls[-1]
    for name, rows in FILES.items():
        assert json.loads(storage.read_file(f"{RAW}/{name}")) == rows


def test_cache_hit_makes_no_call(data_root: UPath) -> None:
    _write_raw()

    def no_client() -> CfbdClient:
        raise AssertionError("The adapter made a client on a cache hit.")

    CfbdAdapter(client_factory=no_client).fetch(SEASON)


def test_second_fetch_makes_no_call(data_root: UPath) -> None:
    transport = FakeTransport()
    adapter = _adapter(transport)
    adapter.fetch(SEASON)
    adapter.fetch(SEASON)
    assert len(transport.urls) == 6


def test_fetch_calls_only_for_missing_files(data_root: UPath) -> None:
    _write_raw({"games_postseason.json": GAMES})
    transport = FakeTransport()
    _adapter(transport).fetch(SEASON)
    assert len(transport.urls) == 5
    assert not any("/games?" in url for url in transport.urls)


def test_refresh_calls_again_and_replaces_the_file(data_root: UPath) -> None:
    _write_raw({**FILES, "games_postseason.json": []})
    transport = FakeTransport()
    _adapter(transport, refresh=True).fetch(SEASON)
    assert len(transport.urls) == 6
    assert json.loads(storage.read_file(f"{RAW}/games_postseason.json")) == GAMES


def test_bad_response_is_not_cached(data_root: UPath) -> None:
    transport = FakeTransport(files={**FILES, "games_postseason.json": {"error": "x"}})  # pyright: ignore[reportArgumentType] -- The test sends a bad body on purpose.
    with pytest.raises(CfbdError, match="not a JSON list"):
        _adapter(transport).fetch(SEASON)
    assert not storage.file_exists(f"{RAW}/games_postseason.json")


def test_budget_error_stops_the_fetch(data_root: UPath) -> None:
    transport = FakeTransport()
    with pytest.raises(CallBudgetError):
        _adapter(transport, max_calls=3).fetch(SEASON)
    assert len(transport.urls) == 2


# Canonical tables


def _canonical(
    files: Mapping[str, list[dict[str, Any]]] = FILES,
) -> dict[schema.TableName, pd.DataFrame]:
    _write_raw(files)
    return CfbdAdapter(client_factory=CfbdClient.from_env).to_canonical(SEASON)


def test_games_keep_only_fbs_games(data_root: UPath) -> None:
    games = _canonical()["games"]
    assert list(games["game_id"]) == ["1", "2", "3"]
    assert list(games["bowl_name"]) == ["Alpha Bowl", "Charlie Bowl", "Echo Bowl"]
    assert list(games["playoff"]) == [False, True, False]
    assert str(games["kickoff_utc"].dtype) == "datetime64[ns, UTC]"


def test_results_keep_only_completed_fbs_games(data_root: UPath) -> None:
    results = _canonical()["results"]
    assert list(results["game_id"]) == ["1", "2"]
    assert list(results["home_points"]) == [31, 31]


def test_lines_have_one_row_for_each_fbs_game_and_provider(data_root: UPath) -> None:
    lines = _canonical()["lines"]
    assert list(zip(lines["game_id"], lines["provider"], strict=True)) == [
        ("1", "Book A"),
        ("1", "Book B"),
    ]
    assert lines["spread_home_open"].iloc[0] == -3.0
    assert pd.isna(lines["total_open"].iloc[0])
    assert lines["total_open"].iloc[1] == 50.0


def test_ratings_have_a_snapshot_for_each_system(data_root: UPath) -> None:
    ratings = _canonical()["ratings"]
    snapshots = dict(zip(ratings["system"], ratings["snapshot"], strict=True))
    assert snapshots == {
        "sp": "end_of_season",
        "fpi": "end_of_season",
        "srs": "end_of_season",
        "elo": "pre_bowl",
    }
    assert "nationalAverages" not in set(ratings["team"])
    assert ratings["rating"].dtype == "float64"


def test_ingest_writes_valid_tables(data_root: UPath) -> None:
    _write_raw()
    keys = CfbdAdapter(client_factory=CfbdClient.from_env).ingest(SEASON)
    assert len(keys) == 4
    assert len(tables.read_table("ratings", SEASON, "cfbd")) == 4


def test_empty_season_gives_empty_valid_tables(data_root: UPath) -> None:
    _write_raw({name: [] for name in FILES})
    keys = CfbdAdapter(client_factory=CfbdClient.from_env).ingest(SEASON)
    for name in ("games", "lines", "ratings", "results"):
        assert tables.read_table(name, SEASON, "cfbd").empty
    assert len(keys) == 4


def test_season_with_no_lines_or_fpi(data_root: UPath) -> None:
    files = {**FILES, "lines_postseason.json": [], "ratings_fpi.json": []}
    _write_raw(files)
    CfbdAdapter(client_factory=CfbdClient.from_env).ingest(SEASON)
    assert tables.read_table("lines", SEASON, "cfbd").empty
    assert "fpi" not in set(tables.read_table("ratings", SEASON, "cfbd")["system"])


@pytest.mark.parametrize("notes", [None, "", "  ", 5])
def test_missing_bowl_name_raises_a_clear_error(data_root: UPath, notes: object) -> None:
    _write_raw({**FILES, "games_postseason.json": [_game(77, "Alpha", "Bravo", notes=notes)]})
    with pytest.raises(CfbdError, match="game 77 has no bowl name"):
        CfbdAdapter(client_factory=CfbdClient.from_env).ingest(SEASON)


@pytest.mark.parametrize("field", ["homeClassification", "awayClassification"])
@pytest.mark.parametrize("value", [None, ""])
def test_missing_classification_raises_a_clear_error(
    data_root: UPath, field: str, value: object
) -> None:
    game = _game(78, "Alpha", "Bravo", **{field: value})
    _write_raw({**FILES, "games_postseason.json": [game]})
    with pytest.raises(CfbdError, match=f"game 78 has no {field}"):
        CfbdAdapter(client_factory=CfbdClient.from_env).ingest(SEASON)


def test_conflicting_ratings_fail_the_schema(data_root: UPath) -> None:
    srs = [{"team": "Alpha", "rating": 7.0}, {"team": "Alpha", "rating": 8.0}]
    _write_raw({**FILES, "ratings_srs.json": srs})
    with pytest.raises(pandera.errors.SchemaErrors):
        CfbdAdapter(client_factory=CfbdClient.from_env).ingest(SEASON)


@pytest.mark.parametrize(
    ("field", "value"),
    [("homePoints", "31"), ("homePoints", 31.5), ("neutralSite", "true"), ("id", None)],
)
def test_wrong_raw_type_fails(data_root: UPath, field: str, value: object) -> None:
    _write_raw({**FILES, "games_postseason.json": [_game(1, "Alpha", "Bravo", **{field: value})]})
    with pytest.raises(CfbdError, match=field):
        _canonical({})


def test_string_spread_fails(data_root: UPath) -> None:
    lines = [{"id": 1, "lines": [{"provider": "Book A", "spread": "-3.5"}]}]
    with pytest.raises(CfbdError, match="spread"):
        _canonical({**FILES, "lines_postseason.json": lines})


# CLI


def test_cli_ingest_reads_the_cache_with_no_key(data_root: UPath) -> None:
    _write_raw()
    result = CliRunner().invoke(app, ["ingest", "--season", str(SEASON)])
    assert result.exit_code == 0, result.output
    assert "interim/2024/games__cfbd.parquet" in result.output


def test_cli_ingest_range_uses_one_client(
    data_root: UPath, monkeypatch: pytest.MonkeyPatch
) -> None:
    transport = FakeTransport()
    made: list[CfbdClient] = []

    def factory() -> CfbdClient:
        made.append(_client(transport))
        return made[-1]

    monkeypatch.setattr(CfbdClient, "from_env", factory)
    result = CliRunner().invoke(app, ["ingest", "--season", "2023", "--to", "2024"])
    assert result.exit_code == 0, result.output
    assert len(made) == 1
    assert transport.all_urls.count(INFO_URL) == 1
    assert len(transport.urls) == 12
    assert "interim/2023/games__cfbd.parquet" in result.output
    assert "interim/2024/games__cfbd.parquet" in result.output


def test_cli_ingest_range_shares_the_cap(data_root: UPath, monkeypatch: pytest.MonkeyPatch) -> None:
    transport = FakeTransport()
    monkeypatch.setattr(CfbdClient, "from_env", lambda: _client(transport, max_calls=8))
    result = CliRunner().invoke(app, ["ingest", "--season", "2023", "--to", "2024"])
    assert result.exit_code == 1
    assert "Season 2024" in result.output
    assert "cap is 8" in result.output
    assert len(transport.all_urls) == 8


def test_cli_ingest_rejects_a_backward_range(data_root: UPath) -> None:
    result = CliRunner().invoke(app, ["ingest", "--season", "2024", "--to", "2023"])
    assert result.exit_code == 1
    assert "before" in result.output


def test_cli_ingest_prints_a_schema_error_with_no_traceback(data_root: UPath) -> None:
    srs = [{"team": "Alpha", "rating": 7.0}, {"team": "Alpha", "rating": 8.0}]
    _write_raw({**FILES, "ratings_srs.json": srs})
    result = CliRunner().invoke(app, ["ingest", "--season", str(SEASON)])
    assert result.exit_code == 1
    assert "breaks its schema" in result.output
    assert "Traceback" not in result.output
    assert isinstance(result.exception, SystemExit)


def test_cli_ingest_without_cache_or_key_fails_clearly(data_root: UPath) -> None:
    result = CliRunner().invoke(app, ["ingest", "--season", str(SEASON)])
    assert result.exit_code == 1
    assert "CFBD_API_KEY" in result.output


# Download only


def test_cli_download_only_writes_raw_files_and_no_tables(
    data_root: UPath, monkeypatch: pytest.MonkeyPatch
) -> None:
    transport = FakeTransport()
    monkeypatch.setattr(CfbdClient, "from_env", lambda: _client(transport))
    result = CliRunner().invoke(
        app, ["ingest", "--season", "2023", "--to", "2024", "--download-only"]
    )
    assert result.exit_code == 0, result.output
    for year in (2023, 2024):
        for name in PATH_TO_FILE.values():
            assert storage.file_exists(f"raw/cfbd/{year}/{name}")
        for name in CfbdAdapter.tables:
            assert not storage.file_exists(tables.table_key(name, year, "cfbd"))
    assert "Seasons downloaded: 2." in result.output
    assert "API calls used: 13," in result.output


def test_cli_download_only_with_cache_makes_no_call(
    data_root: UPath, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_raw()

    def no_client() -> CfbdClient:
        raise AssertionError

    monkeypatch.setattr(CfbdClient, "from_env", no_client)
    result = CliRunner().invoke(app, ["ingest", "--season", str(SEASON), "--download-only"])
    assert result.exit_code == 0, result.output
    assert "Seasons downloaded: 1." in result.output
    assert "API calls used: 0," in result.output


def test_cli_download_only_refresh_calls_again(
    data_root: UPath, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_raw()
    transport = FakeTransport()
    monkeypatch.setattr(CfbdClient, "from_env", lambda: _client(transport))
    result = CliRunner().invoke(
        app, ["ingest", "--season", str(SEASON), "--download-only", "--refresh"]
    )
    assert result.exit_code == 0, result.output
    assert len(transport.urls) == 6
    assert "API calls used: 7," in result.output


def test_cli_download_only_keeps_the_cap(data_root: UPath, monkeypatch: pytest.MonkeyPatch) -> None:
    transport = FakeTransport()
    monkeypatch.setattr(CfbdClient, "from_env", lambda: _client(transport, max_calls=8))
    result = CliRunner().invoke(
        app, ["ingest", "--season", "2023", "--to", "2024", "--download-only"]
    )
    assert result.exit_code == 1
    assert "Season 2024" in result.output
    assert "cap is 8" in result.output
    assert "API calls used: 8," in result.output
    assert len(transport.all_urls) == 8


def test_cli_download_only_keeps_the_floor(
    data_root: UPath, monkeypatch: pytest.MonkeyPatch
) -> None:
    transport = FakeTransport(remaining=["150", "99"])
    monkeypatch.setattr(CfbdClient, "from_env", lambda: _client(transport, min_remaining=100))
    result = CliRunner().invoke(app, ["ingest", "--season", str(SEASON), "--download-only"])
    assert result.exit_code == 1
    assert "floor is 100" in result.output
    assert len(transport.urls) == 2
    assert not storage.file_exists(f"{RAW}/ratings_sp.json")
