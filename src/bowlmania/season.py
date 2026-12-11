"""The typed schema for ``seasons/<year>/season.toml``.

A missing key means that the value is not set yet. Do not use ``0``, ``""``, or
``<...>`` placeholder text as a stand-in. Write times as TOML datetimes in UTC.
"""

from __future__ import annotations

import re
import tomllib
from datetime import datetime, timedelta
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from bowlmania import storage
from bowlmania.schema import MAX_SEASON, MIN_SEASON


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, str_strip_whitespace=True)


_PLACEHOLDER = re.compile(r"<[^<>]*>")


def _not_placeholder(value: str) -> str:
    if _PLACEHOLDER.search(value):
        msg = f"Value {value!r} is placeholder text. Remove the key or set the real value."
        raise ValueError(msg)
    return value


def _zero_offset(value: datetime) -> datetime:
    if value.utcoffset() != timedelta(0):
        msg = f"Time {value.isoformat()} must have a zero UTC offset, such as 'Z' or '+00:00'."
        raise ValueError(msg)
    return value


_Text = Annotated[str, Field(min_length=1), AfterValidator(_not_placeholder)]
_UtcTime = Annotated[AwareDatetime, AfterValidator(_zero_offset)]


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
    first_lock_utc: _UtcTime | None = None


class GameEntry(_Strict):
    """One bowl game. A missing key means that the value is not set yet."""

    game_id: _Text
    bowl_name: _Text | None = None
    home_team: _Text | None = None
    away_team: _Text | None = None
    kickoff_utc: _UtcTime | None = None


class SeasonConfig(_Strict):
    """The settings for one season. A missing ``games`` list means that no game is set yet."""

    season: int = Field(ge=MIN_SEASON, le=MAX_SEASON)
    pool: PoolConfig
    scoring: ScoringConfig
    lock: LockConfig
    games: list[GameEntry] = Field(default_factory=list[GameEntry])

    @model_validator(mode="after")
    def _unique_game_ids(self) -> SeasonConfig:
        ids = [game.game_id for game in self.games]
        repeated = sorted({game_id for game_id in ids if ids.count(game_id) > 1})
        if repeated:
            msg = f"Each game_id must be unique. Repeated: {repeated}."
            raise ValueError(msg)
        return self


def parse_season(text: str) -> SeasonConfig:
    """Validate the text of one ``season.toml`` file.

    Args:
        text: The TOML text.

    Returns:
        The validated settings.

    Raises:
        tomllib.TOMLDecodeError: If the text is not valid TOML.
        pydantic.ValidationError: If the text breaks the schema.
    """
    return SeasonConfig.model_validate(tomllib.loads(text))


def load_season(season: int) -> SeasonConfig:
    """Read and validate ``seasons/<season>/season.toml``.

    Args:
        season: The season year.

    Returns:
        The validated settings.

    Raises:
        ValueError: If the season is not valid, or if the file holds another season.
        pydantic.ValidationError: If the file breaks the schema.
    """
    config = parse_season(storage.read_season_config(season))
    if config.season != season:
        msg = f"The file for season {season} holds season {config.season}."
        raise ValueError(msg)
    return config
