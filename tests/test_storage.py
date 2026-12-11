from pathlib import Path

import pytest

from bowlmania import storage


def test_default_root_is_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(storage.DATA_ROOT_ENV, raising=False)
    assert storage.data_root() == Path("data")


def test_env_var_sets_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv(storage.DATA_ROOT_ENV, str(tmp_path))
    assert storage.raw_dir("espn", 2026) == tmp_path / "raw" / "espn" / "2026"
    assert storage.interim_dir(2026) == tmp_path / "interim" / "2026"
    assert storage.processed_dir(2026) == tmp_path / "processed" / "2026"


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
