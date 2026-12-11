"""Pandera models for the canonical tables.

DRAFT: These columns are a first guess. The data research step will choose the
sources. Change these models after that step, before any adapter writes data.

Every canonical table must pass ``validate`` before code writes it or reads it.
The models do not coerce types. A column with the wrong dtype fails, so that no
lossy cast (such as 24.7 to 24, or "False" to True) can hide bad data.
"""

from collections.abc import Callable
from typing import Any, Literal, cast

import pandas as pd
import pandera.pandas as pa
from pandera.api.pandas.model_config import BaseConfig
from pandera.typing.pandas import Series

from bowlmania.storage import MAX_SEASON, MIN_SEASON

# Pandera reads these annotations at runtime. Do not add
# ``from __future__ import annotations`` to this module.

PICK_SHARE_TOLERANCE = 1e-6

_Decorator = Callable[[Any], Any]
_DecoratorFactory = Callable[..., _Decorator]
# Pandera leaves the parameter types of its check decorators out.
# Each cast below gives the decorator a known type.
column_check = cast("_DecoratorFactory", pa.check)  # pyright: ignore[reportUnknownMemberType] -- see above.
table_check = cast("_DecoratorFactory", pa.dataframe_check)  # pyright: ignore[reportUnknownMemberType] -- see above.


def _season_field() -> Any:
    return pa.Field(ge=MIN_SEASON, le=MAX_SEASON)


def _id_field(*, unique: bool = False) -> Any:
    return pa.Field(str_length={"min_value": 1}, unique=unique)


class _CanonicalConfig(BaseConfig):
    """Settings for every canonical table: no extra columns, and no type coercion."""

    strict = True
    coerce = False


class Games(pa.DataFrameModel):
    """One row for each bowl game in a season."""

    season: Series[int] = _season_field()
    game_id: Series[str] = _id_field(unique=True)
    bowl_name: Series[str] = _id_field()
    # The dtype must be tz-aware UTC. The check below enforces it for any time unit.
    kickoff_utc: Series[Any] = pa.Field(nullable=True)
    home_team: Series[str] = _id_field()
    away_team: Series[str] = _id_field()
    neutral_site: Series[bool]
    playoff: Series[bool]

    Config = _CanonicalConfig

    @column_check("kickoff_utc", name="tz_aware_utc")
    @classmethod
    def _kickoff_is_utc(cls, kickoff: "pd.Series[Any]") -> bool:
        dtype = kickoff.dtype
        return isinstance(dtype, pd.DatetimeTZDtype) and str(dtype.tz) == "UTC"

    @table_check(name="home_team_is_not_away_team")
    @classmethod
    def _teams_differ(cls, table: pd.DataFrame) -> "pd.Series[bool]":
        return table["home_team"] != table["away_team"]


class Lines(pa.DataFrameModel):
    """Betting lines for each game. The spread is from the home team view.

    ``spread_home`` and ``total`` are the last values that the provider gave.
    ``spread_home_open`` and ``total_open`` are the opening values.
    """

    game_id: Series[str] = _id_field()
    provider: Series[str] = _id_field()
    spread_home: Series[float] = pa.Field(nullable=True)
    spread_home_open: Series[float] = pa.Field(nullable=True)
    total: Series[float] = pa.Field(nullable=True, ge=0)
    total_open: Series[float] = pa.Field(nullable=True, ge=0)
    moneyline_home: Series[float] = pa.Field(nullable=True)
    moneyline_away: Series[float] = pa.Field(nullable=True)

    class Config(_CanonicalConfig):
        """One row for each game and provider."""

        strict = True
        coerce = False
        unique = ["game_id", "provider"]  # noqa: RUF012 -- pandera reads a list here.


RATING_SNAPSHOTS = ("pre_bowl", "end_of_season")
"""``pre_bowl``: the value before the first bowl game. ``end_of_season``: the value may
include bowl results."""


class Ratings(pa.DataFrameModel):
    """Team ratings from one rating system in one season."""

    season: Series[int] = _season_field()
    team: Series[str] = _id_field()
    system: Series[str] = _id_field()
    snapshot: Series[str] = pa.Field(isin=list(RATING_SNAPSHOTS))
    rating: Series[float]

    class Config(_CanonicalConfig):
        """One row for each season, team, and system."""

        strict = True
        coerce = False
        unique = ["season", "team", "system"]  # noqa: RUF012 -- pandera reads a list here.


class Results(pa.DataFrameModel):
    """Final scores for each game."""

    game_id: Series[str] = _id_field(unique=True)
    home_points: Series[int] = pa.Field(ge=0)
    away_points: Series[int] = pa.Field(ge=0)

    Config = _CanonicalConfig


class PickShares(pa.DataFrameModel):
    """The share of ESPN players who pick each team, and their mean confidence."""

    game_id: Series[str] = _id_field()
    team: Series[str] = _id_field()
    pick_share: Series[float] = pa.Field(ge=0, le=1)
    mean_confidence: Series[float] = pa.Field(nullable=True, ge=0)

    class Config(_CanonicalConfig):
        """One row for each game and team."""

        strict = True
        coerce = False
        unique = ["game_id", "team"]  # noqa: RUF012 -- pandera reads a list here.

    @table_check(name="pick_shares_sum_to_one")
    @classmethod
    def _shares_sum_to_one(cls, table: pd.DataFrame) -> "pd.Series[bool]":
        totals = table.groupby("game_id")["pick_share"].transform("sum")
        return (totals - 1.0).abs() <= PICK_SHARE_TOLERANCE


class BacktestResults(pa.DataFrameModel):
    """The rows of ``docs/research/results.csv``. This is not a canonical table."""

    run_date: Series[str] = _id_field()
    season: Series[int] = _season_field()
    model: Series[str] = _id_field()
    optimizer: Series[str] = pa.Field(isin=["expected_points", "pool_win"])
    brier: Series[float] = pa.Field(ge=0, le=1)
    log_loss: Series[float] = pa.Field(ge=0)
    points: Series[int] = pa.Field(ge=0)
    pool_rank: Series[pd.Int64Dtype] = pa.Field(nullable=True, ge=1)
    notes: Series[str] = pa.Field(nullable=True)

    Config = _CanonicalConfig


TableName = Literal["games", "lines", "ratings", "results", "pick_shares"]

SCHEMAS: dict[TableName, type[pa.DataFrameModel]] = {
    "games": Games,
    "lines": Lines,
    "ratings": Ratings,
    "results": Results,
    "pick_shares": PickShares,
}


def validate(name: TableName, table: pd.DataFrame) -> pd.DataFrame:
    """Validate one canonical table.

    Args:
        name: The canonical table name.
        table: The table to check.

    Returns:
        The validated table.

    Raises:
        pandera.errors.SchemaErrors: If the table breaks the schema.
    """
    return SCHEMAS[name].validate(table, lazy=True)
