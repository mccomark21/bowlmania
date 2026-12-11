from pathlib import Path

import pandas as pd
import pytest
from upath import UPath

from bowlmania import storage, tables


def test_default_root_is_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(storage.DATA_ROOT_ENV, raising=False)
    assert storage.data_root() == Path("data")


def test_env_var_sets_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, str(tmp_path))
    assert storage.raw_dir("espn", 2026) == tmp_path / "raw" / "espn" / "2026"
    assert storage.interim_dir(2026) == tmp_path / "interim" / "2026"
    assert storage.processed_dir(2026) == tmp_path / "processed" / "2026"


def test_url_root_keeps_the_key_layout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, "memory://bucket/prefix")
    assert str(storage.raw_dir("espn", 2026)) == "memory://bucket/prefix/raw/espn/2026"
    assert str(storage.interim_dir(2026)) == "memory://bucket/prefix/interim/2026"
    assert str(storage.processed_dir(2026)) == "memory://bucket/prefix/processed/2026"


def test_empty_env_var_uses_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, "  ")
    assert storage.data_root() == Path("data")


@pytest.mark.parametrize("source", ["", ".", "..", "a/b", "a\\b"])
def test_bad_source_name_fails(source: str) -> None:
    with pytest.raises(ValueError, match="not valid"):
        storage.raw_dir(source, 2026)


@pytest.mark.parametrize("season", [26, 1999, 2101])
def test_bad_season_fails(season: int) -> None:
    with pytest.raises(ValueError, match="not valid"):
        storage.interim_dir(season)


def test_bytes_round_trip(data_root: UPath) -> None:
    path = storage.raw_dir("espn", 2026) / "bowls.json"
    written = storage.write_file(path, b'{"a": 1}')
    assert written == data_root / "raw" / "espn" / "2026" / "bowls.json"
    assert storage.read_file(path) == b'{"a": 1}'


def test_table_round_trip(data_root: UPath) -> None:
    table = pd.DataFrame({"game_id": ["g1", "g2"], "home_points": [7, 21], "away_points": [3, 0]})
    path = tables.write_table("results", table, 2026, "espn")
    assert path == data_root / "interim" / "2026" / "results__espn.parquet"
    pd.testing.assert_frame_equal(tables.read_table("results", 2026, "espn"), table)
