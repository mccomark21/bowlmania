import io
import os
import sqlite3
from pathlib import Path

import pandas as pd
import pytest
from pandas.io.parsers import read_csv as inner_read_csv
from upath import UPath

from bowlmania import storage, tables
from tests.conftest import DataIOError


def test_default_root_is_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(storage.DATA_ROOT_ENV, raising=False)
    assert storage.data_root() == Path("data")


def test_empty_env_var_uses_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, "  ")
    assert storage.data_root() == Path("data")


def test_key_layout() -> None:
    assert storage.raw_dir("espn", 2026) == "raw/espn/2026"
    assert storage.interim_dir(2026) == "interim/2026"
    assert storage.processed_dir(2026) == "processed/2026"
    assert tables.table_key("results", 2026, "espn") == "interim/2026/results__espn.parquet"


@pytest.mark.parametrize("source", ["", ".", "..", "a/b", "a\\b"])
def test_bad_source_name_fails(source: str) -> None:
    with pytest.raises(ValueError, match="not valid"):
        storage.raw_dir(source, 2026)


@pytest.mark.parametrize("season", [26, 1999, 2101])
def test_bad_season_fails(season: int) -> None:
    with pytest.raises(ValueError, match="not valid"):
        storage.interim_dir(season)


@pytest.mark.parametrize(
    "key",
    [
        "",
        " ",
        "/raw/x",
        "\\raw\\x",
        "C:/Windows/x",
        "s3://bucket/x",
        "file:///tmp/x",
        "raw/../../x",
        "raw/./x",
        "raw//x",
        "raw/x/",
        "raw\\x",
        "raw/x.",
        "raw/x ",
        "raw/espn./x",
    ],
)
def test_bad_key_fails(data_root: UPath, key: str) -> None:
    with pytest.raises(ValueError, match="not valid"):
        storage.write_file(key, b"x")
    with pytest.raises(ValueError, match="not valid"):
        storage.read_file(key)


def test_bytes_round_trip(data_root: UPath) -> None:
    key = f"{storage.raw_dir('espn', 2026)}/bowls.json"
    assert storage.write_file(key, b'{"a": 1}') == key
    assert (data_root / "raw" / "espn" / "2026" / "bowls.json").exists()
    assert storage.read_file(key) == b'{"a": 1}'


def test_table_round_trip(data_root: UPath) -> None:
    table = pd.DataFrame({"game_id": ["g1", "g2"], "home_points": [7, 21], "away_points": [3, 0]})
    key = tables.write_table("results", table, 2026, "espn")
    assert key == "interim/2026/results__espn.parquet"
    assert (data_root / "interim" / "2026" / "results__espn.parquet").exists()
    pd.testing.assert_frame_equal(tables.read_table("results", 2026, "espn"), table)


def test_file_url_root_makes_missing_parent_folders(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "missing" / "data"
    monkeypatch.setenv(storage.DATA_ROOT_ENV, root.as_uri())
    storage.write_file("raw/espn/2026/bowls.json", b"x")
    assert storage.read_file("raw/espn/2026/bowls.json") == b"x"
    assert (root / "raw" / "espn" / "2026" / "bowls.json").is_file()


def test_audit_hook_blocks_open_under_the_data_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, str(tmp_path))
    with pytest.raises(DataIOError):
        (tmp_path / "x.txt").write_text("x", encoding="utf-8")
    with pytest.raises(DataIOError), open(os.path.join(tmp_path, "y.txt"), "w"):  # noqa: PTH118, PTH123 -- The test checks the builtin open.
        pass


def test_audit_hook_allows_open_outside_the_data_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, str(tmp_path / "data"))
    (tmp_path / "x.txt").write_text("x", encoding="utf-8")


def test_runtime_check_blocks_parquet_write_and_read(tmp_path: Path) -> None:
    frame = pd.DataFrame({"a": [1]})
    path = tmp_path / "x.parquet"
    with pytest.raises(DataIOError):
        frame.to_parquet(path)
    with pytest.raises(DataIOError):
        frame.to_csv(path_or_buf=str(path))
    assert not path.exists()
    path.write_bytes(frame.to_parquet())
    with pytest.raises(DataIOError):
        pd.read_parquet(path)
    with pytest.raises(DataIOError):
        inner_read_csv(str(path))


def test_runtime_check_blocks_sqlite3(tmp_path: Path) -> None:
    with pytest.raises(DataIOError):
        sqlite3.connect(tmp_path / "x.db")


def test_runtime_check_allows_buffers() -> None:
    frame = pd.DataFrame({"a": [1]})
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False)
    pd.testing.assert_frame_equal(pd.read_csv(io.StringIO(buffer.getvalue())), frame)
    assert pd.read_parquet(io.BytesIO(frame.to_parquet())).equals(frame)


def test_file_exists(data_root: UPath) -> None:
    assert not storage.file_exists("raw/cfbd/2024/games.json")
    storage.write_file("raw/cfbd/2024/games.json", b"[]")
    assert storage.file_exists("raw/cfbd/2024/games.json")
    assert not storage.file_exists("raw/cfbd/2024")


def test_file_exists_rejects_a_bad_key(data_root: UPath) -> None:
    with pytest.raises(ValueError, match="not valid"):
        storage.file_exists("../outside.json")


def test_read_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BOWLMANIA_TEST_VALUE", raising=False)
    assert storage.read_env("BOWLMANIA_TEST_VALUE") is None
    monkeypatch.setenv("BOWLMANIA_TEST_VALUE", "   ")
    assert storage.read_env("BOWLMANIA_TEST_VALUE") is None
    monkeypatch.setenv("BOWLMANIA_TEST_VALUE", " value ")
    assert storage.read_env("BOWLMANIA_TEST_VALUE") == "value"
