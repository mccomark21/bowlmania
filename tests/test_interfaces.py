from pathlib import Path

import pandas as pd
import pandera.errors
import pytest
from typer.testing import CliRunner

from bowlmania import schema
from bowlmania.cli import app
from bowlmania.models.base import WinProbabilityModel
from bowlmania.models.spread_baseline import SpreadBaseline
from bowlmania.sources.base import SourceAdapter


def test_spread_baseline_follows_protocol() -> None:
    assert isinstance(SpreadBaseline(), WinProbabilityModel)


class _BadAdapter(SourceAdapter):
    name = "fake"
    tables = ("results",)

    def fetch(self, season: int) -> None:
        return None

    def to_canonical(self, season: int) -> dict[schema.TableName, pd.DataFrame]:
        return {
            "results": pd.DataFrame({"game_id": ["g1"], "home_points": [-1], "away_points": [3]})
        }


def test_adapter_does_not_write_a_bad_table(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("BOWLMANIA_DATA_ROOT", str(tmp_path))
    with pytest.raises(pandera.errors.SchemaErrors):
        _BadAdapter().ingest(2026)
    assert not list(tmp_path.rglob("*.parquet"))


@pytest.mark.parametrize("command", ["ingest", "predict", "optimize", "backtest"])
def test_cli_stub_exits_with_error(command: str) -> None:
    result = CliRunner().invoke(app, [command, "--season", "2026"])
    assert result.exit_code == 1
