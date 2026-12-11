from pathlib import Path

import pandas as pd
import pandera.errors
import pytest
from typer.testing import CliRunner

from bowlmania import schema, tables
from bowlmania.cli import app
from bowlmania.models.base import WinProbabilityModel
from bowlmania.models.spread_baseline import SpreadBaseline
from bowlmania.sources.base import SourceAdapter


def test_spread_baseline_follows_protocol() -> None:
    assert isinstance(SpreadBaseline(), WinProbabilityModel)


def _results(home_points: int) -> pd.DataFrame:
    return pd.DataFrame({"game_id": ["g1"], "home_points": [home_points], "away_points": [3]})


class _FakeAdapter(SourceAdapter):
    name = "fake"

    def __init__(
        self,
        declared: tuple[schema.TableName, ...],
        frames: dict[schema.TableName, pd.DataFrame],
    ) -> None:
        self.tables = declared
        self._frames = frames

    def fetch(self, season: int) -> None:
        return None

    def to_canonical(self, season: int) -> dict[schema.TableName, pd.DataFrame]:
        return self._frames


@pytest.fixture
def data_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    monkeypatch.setenv("BOWLMANIA_DATA_ROOT", str(tmp_path))
    return tmp_path


def test_adapter_writes_a_good_table(data_root: Path) -> None:
    paths = _FakeAdapter(("results",), {"results": _results(7)}).ingest(2026)
    assert [p.name for p in paths] == ["results__fake.parquet"]
    assert tables.read_table("results", 2026, "fake")["home_points"].tolist() == [7]


def test_adapter_does_not_write_a_bad_table(data_root: Path) -> None:
    with pytest.raises(pandera.errors.SchemaErrors):
        _FakeAdapter(("results",), {"results": _results(-1)}).ingest(2026)
    assert not list(data_root.rglob("*.parquet"))


def test_adapter_fails_when_a_declared_table_is_missing(data_root: Path) -> None:
    with pytest.raises(ValueError, match="Missing"):
        _FakeAdapter(("results", "games"), {"results": _results(7)}).ingest(2026)
    assert not list(data_root.rglob("*.parquet"))


def test_adapter_fails_on_an_undeclared_table(data_root: Path) -> None:
    with pytest.raises(ValueError, match="Not declared"):
        _FakeAdapter((), {"results": _results(7)}).ingest(2026)


def test_read_table_validates(data_root: Path) -> None:
    path = tables.table_path("results", 2026, "fake")
    path.parent.mkdir(parents=True)
    _results(-1).to_parquet(path, index=False)
    with pytest.raises(pandera.errors.SchemaErrors):
        tables.read_table("results", 2026, "fake")


@pytest.mark.parametrize("command", ["ingest", "predict", "optimize", "backtest"])
def test_cli_stub_exits_with_error(command: str) -> None:
    result = CliRunner().invoke(app, [command, "--season", "2026"])
    assert result.exit_code == 1
