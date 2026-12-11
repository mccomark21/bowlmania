"""The typed schema for ``seasons/<year>/season.toml``."""

from __future__ import annotations

import tomllib
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from bowlmania.schema import MAX_SEASON, MIN_SEASON

if TYPE_CHECKING:
    from pathlib import Path


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


_Text = Annotated[str, Field(min_length=1)]


class PoolConfig(_Strict):
    """The pool settings. A missing ``size`` means that the value is not set yet."""

    size: int | None = Field(default=None, ge=1)
    optimizer: Literal["expected_points", "pool_win"]


class ScoringConfig(_Strict):
    """The scoring settings."""

    min_points: int = Field(ge=0)
    tiebreaker: bool


class LockConfig(_Strict):
    """The lock rule. A missing ``first_lock_utc`` means that ESPN has not posted it yet."""

    rule: Literal["all_at_first_kickoff", "per_game_at_kickoff"]
    first_lock_utc: _Text | None = None


class GameEntry(_Strict):
    """One bowl game. A missing key means that the value is not set yet."""

    game_id: _Text
    bowl_name: _Text | None = None
    home_team: _Text | None = None
    away_team: _Text | None = None
    kickoff_utc: _Text | None = None


class SeasonConfig(_Strict):
    """The settings for one season. A missing ``games`` list means that no game is set yet."""

    season: int = Field(ge=MIN_SEASON, le=MAX_SEASON)
    pool: PoolConfig
    scoring: ScoringConfig
    lock: LockConfig
    games: list[GameEntry] = Field(default_factory=list[GameEntry])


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
