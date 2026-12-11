"""The CollegeFootballData.com (CFBD) source: a client with a call budget, and an adapter.

The free CFBD key allows 1,000 calls a month. The client guards that budget:

- Before its first data call, the client calls ``/info`` and reads ``remainingCalls``.
  If that call fails or gives no valid value, the client makes no data call.
- Each response carries ``X-CallLimit-Remaining``. When the last value is below the floor,
  the client refuses the next call.
- Each client instance makes at most ``max_calls`` calls, ``/info`` included.
  One CLI run uses one client, also for a range of seasons.
- A data response with no valid ``X-CallLimit-Remaining`` header stops all later calls.
- The client waits at least ``min_interval`` seconds between the starts of two calls,
  because CFBD has a burst limit that it does not state.
- A 429 response stops the run with ``RateLimitError``. The client does not retry.

The adapter reads a raw file from storage when it exists, and calls the API only when
the file does not exist or when ``refresh`` is set.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import urlencode

import pandas as pd

from bowlmania import schema, storage
from bowlmania.sources import http
from bowlmania.sources.base import SourceAdapter

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

API_KEY_ENV = "CFBD_API_KEY"
BASE_URL = "https://api.collegefootballdata.com"
REMAINING_HEADER = "x-calllimit-remaining"
DEFAULT_MIN_REMAINING = 100
DEFAULT_MAX_CALLS = 200
# On 2026-12-11, about 40 calls with no pause got HTTP 429. The burst limit is not known.
DEFAULT_MIN_INTERVAL_SECONDS = 2.0
TOO_MANY_REQUESTS = 429
RETRY_AFTER_HEADER = "retry-after"
FBS = "fbs"


class CfbdError(RuntimeError):
    """A CFBD call failed, or the client cannot make a call."""


class CallBudgetError(CfbdError):
    """The client refused a call to protect the monthly call budget. It made no call."""


@dataclass(frozen=True)
class CallSpacing:
    """The least time between the starts of two calls, and the functions that measure it.

    Attributes:
        min_interval: The least time in seconds between the starts of two calls.
            The first call has no wait.
        clock: The function that gives the time in seconds. Tests give a fake one.
        sleep: The function that waits a number of seconds. Tests give a fake one.
    """

    min_interval: float = DEFAULT_MIN_INTERVAL_SECONDS
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep


class RateLimitError(CfbdError):
    """CFBD returned status 429 (too many requests). The client does not retry."""


class CfbdClient:
    """Send GET requests to the CFBD API, and refuse calls that break the call budget."""

    def __init__(
        self,
        api_key: str,
        *,
        transport: http.Transport = http.get,
        min_remaining: int = DEFAULT_MIN_REMAINING,
        max_calls: int = DEFAULT_MAX_CALLS,
        spacing: CallSpacing | None = None,
    ) -> None:
        """Make a client.

        Args:
            api_key: The CFBD API key.
            transport: The function that sends one request. Tests give a fake one.
            min_remaining: The floor. The client refuses a call when the last remaining
                call count, from ``/info`` or ``X-CallLimit-Remaining``, is below this number.
            max_calls: The most calls that this client makes, ``/info`` included.
            spacing: The least time between two calls. The default is
                ``DEFAULT_MIN_INTERVAL_SECONDS`` with the real clock.

        Raises:
            ValueError: If the key is empty, or if a limit or the interval is negative.
        """
        if not api_key.strip():
            msg = "The CFBD API key is empty."
            raise ValueError(msg)
        if min_remaining < 0 or max_calls < 0:
            msg = "The call floor and the call cap must be 0 or more."
            raise ValueError(msg)
        spacing = spacing or CallSpacing()
        if spacing.min_interval < 0:
            msg = "The minimum interval between calls must be 0 or more seconds."
            raise ValueError(msg)
        self._api_key = api_key
        self._transport = transport
        self.min_remaining = min_remaining
        self.max_calls = max_calls
        self.spacing = spacing
        self._last_start: float | None = None
        self.calls = 0
        self.remaining: int | None = None
        self._header_missing = False
        self._info_state: str = "unchecked"

    @classmethod
    def from_env(cls) -> CfbdClient:
        """Make a client with the key in the ``CFBD_API_KEY`` environment variable.

        Returns:
            The client, with the default floor and cap.

        Raises:
            CfbdError: If ``CFBD_API_KEY`` is not set or is empty.
        """
        key = storage.read_env(API_KEY_ENV)
        if key is None:
            msg = f"Set the environment variable {API_KEY_ENV} to your CFBD API key."
            raise CfbdError(msg)
        return cls(key)

    def _check_cap(self, url: str) -> None:
        if self.calls >= self.max_calls:
            msg = (
                f"The client refused {url}: this run made {self.calls} calls, "
                f"and the cap is {self.max_calls}. The client made no call."
            )
            raise CallBudgetError(msg)

    def _check_budget(self, url: str) -> None:
        self._check_cap(url)
        if self._info_state != "ok":
            msg = (
                f"The client refused {url}: the /info call did not give the remaining "
                "call count, so the remaining budget is not known. The client made no call."
            )
            raise CallBudgetError(msg)
        if self._header_missing:
            msg = (
                f"The client refused {url}: the last response had no valid "
                f"{REMAINING_HEADER} header, so the remaining budget is not known. "
                "The client made no call."
            )
            raise CallBudgetError(msg)
        if self.remaining is None or self.remaining < self.min_remaining:
            msg = (
                f"The client refused {url}: CFBD reports {self.remaining} calls left this month, "
                f"and the floor is {self.min_remaining}. The client made no call."
            )
            raise CallBudgetError(msg)

    def get(self, path: str, params: Mapping[str, str | int]) -> bytes:
        """Send one GET request, if the call budget allows it.

        Args:
            path: The endpoint path, such as ``/games``.
            params: The query parameters.

        Returns:
            The response body.

        Raises:
            CallBudgetError: If the call breaks the floor or the cap. The client makes no call.
            RateLimitError: If the status is 429. The client does not retry.
            CfbdError: If the status is not 200.
        """
        url = f"{BASE_URL}{path}?{urlencode(params)}"
        if self._info_state == "unchecked":
            self._read_info()
        self._check_budget(url)
        response = self._send(path, url)
        self._read_remaining(response.headers)
        if response.status != 200:  # noqa: PLR2004 -- 200 is the HTTP OK status.
            msg = f"CFBD returned status {response.status} for {url}."
            raise CfbdError(msg)
        return response.body

    def _send(self, path: str, url: str) -> http.Response:
        """Wait for the minimum interval, then send one request and count it.

        Raises:
            RateLimitError: If the status is 429.
        """
        if self._last_start is not None:
            wait = self.spacing.min_interval - (self.spacing.clock() - self._last_start)
            if wait > 0:
                self.spacing.sleep(wait)
        self._last_start = self.spacing.clock()
        self.calls += 1
        response = self._transport(url, self._headers())
        if response.status == TOO_MANY_REQUESTS:
            retry_after = response.headers.get(RETRY_AFTER_HEADER, "").strip()
            advice = (
                f"The Retry-After value is {retry_after!r}."
                if retry_after
                else "The response had no Retry-After header."
            )
            msg = (
                f"CFBD returned status 429 (too many requests) for the endpoint {path} "
                f"({url}). This run made {self.calls} calls, /info included. {advice} "
                "The client did not retry. Wait, then run again."
            )
            raise RateLimitError(msg)
        return response

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}", "Accept": "application/json"}

    def _read_info(self) -> None:
        """Call ``/info`` once and read ``remainingCalls``.

        The call counts against the cap. One probe on 2026-12-11 saw that ``/info`` did not
        count against the CFBD budget, but the client does not depend on that.
        If the call fails or gives no valid value, the client makes no later call.

        Raises:
            RateLimitError: If the status is 429.
        """
        url = f"{BASE_URL}/info"
        self._check_cap(url)
        self._info_state = "failed"
        response = self._send("/info", url)
        if response.status != 200:  # noqa: PLR2004 -- 200 is the HTTP OK status.
            return
        try:
            info: object = json.loads(response.body)
        except json.JSONDecodeError:
            return
        if not isinstance(info, dict):
            return
        value = cast("dict[str, object]", info).get("remainingCalls")
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return
        self.remaining = value
        self._info_state = "ok"

    def _read_remaining(self, headers: Mapping[str, str]) -> None:
        value = headers.get(REMAINING_HEADER, "").strip()
        if not value.isdigit():
            self._header_missing = True
            return
        self.remaining = int(value)


@dataclass(frozen=True)
class _Endpoint:
    """One CFBD call for one season, and the raw file that holds its response."""

    file: str
    path: str
    params: Mapping[str, str]


_ENDPOINTS: tuple[_Endpoint, ...] = (
    _Endpoint("games_postseason.json", "/games", {"seasonType": "postseason"}),
    _Endpoint("lines_postseason.json", "/lines", {"seasonType": "postseason"}),
    _Endpoint("ratings_sp.json", "/ratings/sp", {}),
    _Endpoint("ratings_fpi.json", "/ratings/fpi", {}),
    _Endpoint("ratings_srs.json", "/ratings/srs", {}),
    _Endpoint("ratings_elo_regular.json", "/ratings/elo", {"seasonType": "regular"}),
)
_ENDPOINT_BY_FILE = {endpoint.file: endpoint for endpoint in _ENDPOINTS}

# Each rating system: the raw file, the field that holds the value, and the snapshot.
# On 2026-12-11 the Elo value from seasonType=regular matched the pre-game Elo of a
# team's first bowl game. SP+, FPI and SRS have no week setting and may include bowl results.
_RATING_SYSTEMS: tuple[tuple[str, str, str, str], ...] = (
    ("sp", "ratings_sp.json", "rating", "end_of_season"),
    ("fpi", "ratings_fpi.json", "fpi", "end_of_season"),
    ("srs", "ratings_srs.json", "rating", "end_of_season"),
    ("elo", "ratings_elo_regular.json", "elo", "pre_bowl"),
)
# The SP+ response holds one row with the national averages. It is not a team.
_NOT_TEAMS = frozenset({"nationalAverages"})


def _number(row: Mapping[str, Any], field: str) -> float | None:
    value = row.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        msg = f"CFBD field {field!r} is {value!r}. Expected a number or null."
        raise CfbdError(msg)
    return float(value)


def _integer(row: Mapping[str, Any], field: str) -> int:
    value = row.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"CFBD field {field!r} is {value!r}. Expected an integer."
        raise CfbdError(msg)
    return value


def _text(row: Mapping[str, Any], field: str) -> str:
    value = row.get(field)
    if not isinstance(value, str):
        msg = f"CFBD field {field!r} is {value!r}. Expected a string."
        raise CfbdError(msg)
    return value


def _optional_text(row: Mapping[str, Any], field: str) -> str | None:
    value = row.get(field)
    if value is None:
        return None
    return _text(row, field)


def _flag(row: Mapping[str, Any], field: str) -> bool:
    value = row.get(field)
    if not isinstance(value, bool):
        msg = f"CFBD field {field!r} is {value!r}. Expected true or false."
        raise CfbdError(msg)
    return value


def _rows(data: bytes, file: str) -> list[dict[str, Any]]:
    """Parse one raw response. It must be a JSON list of objects."""
    try:
        parsed: object = json.loads(data)
    except json.JSONDecodeError as error:
        msg = f"The CFBD response for {file} is not valid JSON."
        raise CfbdError(msg) from error
    if not isinstance(parsed, list):
        msg = f"The CFBD response for {file} is not a JSON list."
        raise CfbdError(msg)
    items = cast("list[object]", parsed)
    if not all(isinstance(item, dict) for item in items):
        msg = f"The CFBD response for {file} holds an item that is not a JSON object."
        raise CfbdError(msg)
    return cast("list[dict[str, Any]]", items)


def _is_fbs_game(row: Mapping[str, Any]) -> bool:
    """Return whether both teams are FBS. A missing classification raises an error."""
    for field in ("homeClassification", "awayClassification"):
        if not isinstance(row.get(field), str) or not row[field]:
            msg = (
                f"CFBD game {row.get('id')!r} has no {field}. "
                "The adapter cannot tell if the game is FBS vs FBS."
            )
            raise CfbdError(msg)
    return row["homeClassification"] == FBS and row["awayClassification"] == FBS


class CfbdAdapter(SourceAdapter):
    """Write the ``games``, ``lines``, ``ratings`` and ``results`` tables from CFBD.

    The adapter keeps only games where both teams are FBS. The team names are the CFBD names.
    """

    name = "cfbd"
    tables: tuple[schema.TableName, ...] = ("games", "lines", "ratings", "results")

    def __init__(
        self,
        *,
        refresh: bool = False,
        client_factory: Callable[[], CfbdClient] | None = None,
    ) -> None:
        """Make an adapter.

        Args:
            refresh: If True, call the API for each file, also when the raw file exists.
            client_factory: The function that makes the client. The default is
                ``CfbdClient.from_env``. The adapter calls it only when it must make a call,
                so a run that reads only raw files needs no key.
        """
        self.refresh = refresh
        self._client_factory = client_factory
        self._client: CfbdClient | None = None

    @property
    def calls(self) -> int:
        """The number of API calls that this adapter's client made, ``/info`` included.

        The value is 0 when the adapter made no client, because every file came from the cache.
        """
        return 0 if self._client is None else self._client.calls

    def _get_client(self) -> CfbdClient:
        if self._client is None:
            factory = self._client_factory or CfbdClient.from_env
            self._client = factory()
        return self._client

    def fetch(self, season: int) -> None:
        """Write each raw response for one season under ``storage.raw_dir("cfbd", season)``.

        The method calls the API only for a file that does not exist, or for every file
        when ``refresh`` is True. It writes a file only after the response parses.

        Args:
            season: The season year.

        Raises:
            CallBudgetError: If a call breaks the call budget.
            CfbdError: If a call fails or a response is not a JSON list of objects.
        """
        folder = storage.raw_dir(self.name, season)
        for endpoint in _ENDPOINTS:
            key = f"{folder}/{endpoint.file}"
            if not self.refresh and storage.file_exists(key):
                continue
            body = self._get_client().get(endpoint.path, {"year": season, **endpoint.params})
            _rows(body, endpoint.file)
            storage.write_file(key, body)

    def _read(self, season: int, file: str) -> list[dict[str, Any]]:
        endpoint = _ENDPOINT_BY_FILE[file]
        key = f"{storage.raw_dir(self.name, season)}/{endpoint.file}"
        return _rows(storage.read_file(key), endpoint.file)

    def to_canonical(self, season: int) -> dict[schema.TableName, pd.DataFrame]:
        """Read the raw files for one season and return the canonical tables.

        Args:
            season: The season year.

        Returns:
            The ``games``, ``lines``, ``ratings`` and ``results`` tables. A table is empty
            when CFBD has no data for the season.

        Raises:
            CfbdError: If a raw field has the wrong type.
        """
        games = [row for row in self._read(season, "games_postseason.json") if _is_fbs_game(row)]
        game_ids = {str(_integer(row, "id")) for row in games}
        lines = self._read(season, "lines_postseason.json")
        return {
            "games": _games_table(season, games),
            "lines": _lines_table(lines, game_ids),
            "ratings": self._ratings_table(season),
            "results": _results_table(games),
        }

    def _ratings_table(self, season: int) -> pd.DataFrame:
        records: list[tuple[str, str, str, float]] = []
        for system, file, field, snapshot in _RATING_SYSTEMS:
            seen: set[tuple[str, float]] = set()
            for row in self._read(season, file):
                team = _text(row, "team")
                rating = _number(row, field)
                if team in _NOT_TEAMS or rating is None or (team, rating) in seen:
                    # The SRS response can list a team twice with the same value.
                    # A team with two different values stays, and the schema rejects it.
                    continue
                seen.add((team, rating))
                records.append((team, system, snapshot, rating))
        return pd.DataFrame(
            {
                "season": pd.Series([season] * len(records), dtype="int64"),
                "team": pd.Series([r[0] for r in records], dtype="str"),
                "system": pd.Series([r[1] for r in records], dtype="str"),
                "snapshot": pd.Series([r[2] for r in records], dtype="str"),
                "rating": pd.Series([r[3] for r in records], dtype="float64"),
            }
        )


def _bowl_name(row: Mapping[str, Any]) -> str:
    """Return the bowl name from the notes field. A null or empty note raises an error."""
    notes = row.get("notes")
    if not isinstance(notes, str) or not notes.strip():
        msg = f"CFBD game {row.get('id')!r} has no bowl name in the notes field: {notes!r}."
        raise CfbdError(msg)
    return notes


def _games_table(season: int, games: list[dict[str, Any]]) -> pd.DataFrame:
    kickoffs = pd.Series([_optional_text(row, "startDate") for row in games], dtype="str")
    return pd.DataFrame(
        {
            "season": pd.Series([season] * len(games), dtype="int64"),
            "game_id": pd.Series([str(_integer(row, "id")) for row in games], dtype="str"),
            "bowl_name": pd.Series([_bowl_name(row) for row in games], dtype="str"),
            "kickoff_utc": pd.to_datetime(kickoffs, utc=True).astype("datetime64[ns, UTC]"),
            "home_team": pd.Series([_text(row, "homeTeam") for row in games], dtype="str"),
            "away_team": pd.Series([_text(row, "awayTeam") for row in games], dtype="str"),
            "neutral_site": pd.Series([_flag(row, "neutralSite") for row in games], dtype="bool"),
            # CFBD gives an object for a playoff game and null for other games.
            "playoff": pd.Series([row.get("playoff") is not None for row in games], dtype="bool"),
        }
    )


def _lines_table(lines: list[dict[str, Any]], game_ids: set[str]) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for game in lines:
        game_id = str(_integer(game, "id"))
        if game_id not in game_ids:
            continue
        providers = cast("list[dict[str, Any]]", game.get("lines") or [])
        records.extend(
            {
                "game_id": game_id,
                "provider": _text(line, "provider"),
                "spread_home": _number(line, "spread"),
                "spread_home_open": _number(line, "spreadOpen"),
                "total": _number(line, "overUnder"),
                "total_open": _number(line, "overUnderOpen"),
                "moneyline_home": _number(line, "homeMoneyline"),
                "moneyline_away": _number(line, "awayMoneyline"),
            }
            for line in providers
        )
    floats = (
        "spread_home",
        "spread_home_open",
        "total",
        "total_open",
        "moneyline_home",
        "moneyline_away",
    )
    columns: dict[str, pd.Series[Any]] = {
        "game_id": pd.Series([r["game_id"] for r in records], dtype="str"),
        "provider": pd.Series([r["provider"] for r in records], dtype="str"),
    }
    for name in floats:
        columns[name] = pd.Series([r[name] for r in records], dtype="float64")
    return pd.DataFrame(columns)


def _results_table(games: list[dict[str, Any]]) -> pd.DataFrame:
    done = [row for row in games if row.get("completed") is True]
    return pd.DataFrame(
        {
            "game_id": pd.Series([str(_integer(row, "id")) for row in done], dtype="str"),
            "home_points": pd.Series([_integer(row, "homePoints") for row in done], dtype="int64"),
            "away_points": pd.Series([_integer(row, "awayPoints") for row in done], dtype="int64"),
        }
    )
