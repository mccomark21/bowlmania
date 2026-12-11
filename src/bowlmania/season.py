"""The typed schema for ``seasons/<year>/season.toml``."""

from __future__ import annotations

import tomllib
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from bowlmania.schema import MAX_SEASON, MIN_SEASON

if TYPE_CHECKING:
    from pathlib import Path


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class PoolConfig(_Strict):
    """The pool settings. A size of 0 means that the value is not set yet."""

    size: int = Field(ge=0)
    optimizer: Literal["expected_points", "pool_win"]


class ScoringConfig(_Strict):
    """The scoring settings."""

    min_points: int = Field(ge=0)
    tiebreaker: bool


class LockConfig(_Strict):
    """The lock rule. An empty ``first_lock_utc`` means that ESPN has not posted it yet."""

    rule: Literal["all_at_first_kickoff", "per_game_at_kickoff"]
    first_lock_utc: str


class GameEntry(_Strict):
    """One bowl game. Empty strings mean that the template is not filled in yet."""

    game_id: str
    bowl_name: str
    home_team: str
    away_team: str
    kickoff_utc: str


class SeasonConfig(_Strict):
    """The settings for one season."""

    season: int = Field(ge=MIN_SEASON, le=MAX_SEASON)
    pool: PoolConfig
    scoring: ScoringConfig
    lock: LockConfig
    games: list[GameEntry]


def load_season(path: Path) -> SeasonConfig:
    """Read and validate one ``season.toml`` file.

    Args:
        path: The path of the file.

    Returns:
        The validated settings.

    Raises:
        pydantic.ValidationError: If the file breaks the schema.
    """
    with path.open("rb") as handle:
        return SeasonConfig.model_validate(tomllib.load(handle))
