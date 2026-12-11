from datetime import UTC, datetime

import pydantic
import pytest

from bowlmania.season import load_season, parse_season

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
first_lock_utc = 2026-12-13T17:00:00Z

[[games]]
game_id = "g1"
bowl_name = "Test Bowl"
home_team = "Home"
away_team = "Away"
kickoff_utc = 2026-12-13T17:00:00+00:00

[[games]]
game_id = "g2"
"""


def test_season_template_is_valid() -> None:
    config = load_season(2026)
    assert config.season == 2026


def test_missing_keys_mean_not_set() -> None:
    config = load_season(2026)
    assert config.pool.size is None
    assert config.lock.first_lock_utc is None
    assert config.games == []


def test_load_season_rejects_a_bad_year() -> None:
    with pytest.raises(ValueError, match="not valid"):
        load_season(26)


def test_filled_season_file_is_valid() -> None:
    config = parse_season(FILLED)
    assert config.pool.size == 25
    assert config.lock.first_lock_utc == datetime(2026, 12, 13, 17, tzinfo=UTC)
    assert [game.game_id for game in config.games] == ["g1", "g2"]
    assert config.games[1].home_team is None


def test_game_id_is_case_sensitive() -> None:
    config = parse_season(FILLED.replace('game_id = "g2"', 'game_id = "G1"'))
    assert [game.game_id for game in config.games] == ["g1", "G1"]


def test_text_is_stripped() -> None:
    config = parse_season(FILLED.replace('home_team = "Home"', 'home_team = "  Home "'))
    assert config.games[0].home_team == "Home"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('optimizer = "pool_win"', 'optimizer = "guess"'),
        ("size = 25", "size = 0"),
        ("size = 25", "size = -1"),
        ("season = 2026", 'season = "2026"'),
        ("tiebreaker = true", "tiebreaker = true\nextra = 1"),
        ("first_lock_utc = 2026-12-13T17:00:00Z", 'first_lock_utc = ""'),
        ("first_lock_utc = 2026-12-13T17:00:00Z", 'first_lock_utc = "2026-12-13T17:00:00Z"'),
        ("first_lock_utc = 2026-12-13T17:00:00Z", "first_lock_utc = 2026-12-13T17:00:00"),
        ("kickoff_utc = 2026-12-13T17:00:00+00:00", "kickoff_utc = 2026-12-13"),
        ('game_id = "g1"', 'game_id = ""'),
        ('game_id = "g1"', 'game_id = "   "'),
        ('game_id = "g1"', 'game_id = "<id>"'),
        ('home_team = "Home"', 'home_team = ""'),
        ('home_team = "Home"', 'home_team = " <team> "'),
        ('game_id = "g2"', 'game_id = "g1"'),
        ('bowl_name = "Test Bowl"', 'bowl_name = "<name> Bowl"'),
        ('home_team = "Home"', 'home_team = "Home <team>"'),
        ("kickoff_utc = 2026-12-13T17:00:00+00:00", "kickoff_utc = 2026-12-13T12:00:00-05:00"),
        ("first_lock_utc = 2026-12-13T17:00:00Z", "first_lock_utc = 2026-12-13T18:00:00+01:00"),
    ],
)
def test_bad_season_file_fails(old: str, new: str) -> None:
    assert old in FILLED
    with pytest.raises(pydantic.ValidationError):
        parse_season(FILLED.replace(old, new, 1))
