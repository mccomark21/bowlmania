from pathlib import Path

import pydantic
import pytest

from bowlmania.season import load_season

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = REPO_ROOT / "seasons" / "2026" / "season.toml"

FILLED = """
season = 2026

[pool]
size = 25
optimizer = "pool_win"

[scoring]
min_points = 1
tiebreaker = true

[lock]
rule = "per_game_at_kickoff"
first_lock_utc = "2026-12-13T17:00:00+00:00"

[[games]]
game_id = "g1"
bowl_name = "Test Bowl"
home_team = "Home"
away_team = "Away"
kickoff_utc = "2026-12-13T17:00:00+00:00"
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "season.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_season_template_is_valid() -> None:
    config = load_season(TEMPLATE)
    assert config.season == 2026


def test_missing_keys_mean_not_set() -> None:
    config = load_season(TEMPLATE)
    assert config.pool.size is None
    assert config.lock.first_lock_utc is None
    assert config.games == []


def test_filled_season_file_is_valid(tmp_path: Path) -> None:
    config = load_season(_write(tmp_path, FILLED))
    assert config.pool.size == 25
    assert config.lock.first_lock_utc == "2026-12-13T17:00:00+00:00"
    assert [game.game_id for game in config.games] == ["g1"]


def test_game_with_only_an_id_is_valid(tmp_path: Path) -> None:
    text = FILLED.split("[[games]]", maxsplit=1)[0] + '[[games]]\ngame_id = "g1"\n'
    config = load_season(_write(tmp_path, text))
    assert config.games[0].home_team is None


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('optimizer = "pool_win"', 'optimizer = "guess"'),
        ("size = 25", "size = 0"),
        ("size = 25", "size = -1"),
        ("season = 2026", 'season = "2026"'),
        ("tiebreaker = true", "tiebreaker = true\nextra = 1"),
        ('first_lock_utc = "2026-12-13T17:00:00+00:00"', 'first_lock_utc = ""'),
        ('game_id = "g1"', 'game_id = ""'),
        ('home_team = "Home"', 'home_team = ""'),
    ],
)
def test_bad_season_file_fails(tmp_path: Path, old: str, new: str) -> None:
    assert old in FILLED
    path = _write(tmp_path, FILLED.replace(old, new, 1))
    with pytest.raises(pydantic.ValidationError):
        load_season(path)
