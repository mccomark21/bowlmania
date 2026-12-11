"""Pandera models for the canonical tables.

DRAFT: These columns are a first guess. The data research step will choose the
sources. Change these models after that step, before any adapter writes data.

Every canonical table must pass ``validate`` before code writes it or reads it.
"""

from typing import Literal

import pandas as pd
import pandera.pandas as pa
from pandera.api.pandas.model_config import BaseConfig
from pandera.typing.pandas import Series

# Pandera reads these annotations at runtime. Do not add
# ``from __future__ import annotations`` to this module.


class _CanonicalConfig(BaseConfig):
    """Settings for every canonical table: no extra columns, and coerce types."""

    strict = True
    coerce = True


class Games(pa.DataFrameModel):
    """One row for each bowl game in a season."""

    season: Series[int] = pa.Field(ge=1900)
    game_id: Series[str] = pa.Field(unique=True)
    bowl_name: Series[str]
    kickoff_utc: Series[pd.Timestamp] = pa.Field(nullable=True)
    home_team: Series[str]
    away_team: Series[str]
    neutral_site: Series[bool]

    Config = _CanonicalConfig


class Lines(pa.DataFrameModel):
    """Betting lines for each game. The spread is from the home team view."""

    game_id: Series[str]
    provider: Series[str]
    spread_home: Series[float] = pa.Field(nullable=True)
    total: Series[float] = pa.Field(nullable=True, ge=0)
    moneyline_home: Series[float] = pa.Field(nullable=True)
    moneyline_away: Series[float] = pa.Field(nullable=True)

    Config = _CanonicalConfig


class Ratings(pa.DataFrameModel):
    """Team ratings from one rating system at one point in a season."""

    season: Series[int] = pa.Field(ge=1900)
    team: Series[str]
    system: Series[str]
    rating: Series[float]

    Config = _CanonicalConfig


class Results(pa.DataFrameModel):
    """Final scores for each game."""

    game_id: Series[str] = pa.Field(unique=True)
    home_points: Series[int] = pa.Field(ge=0)
    away_points: Series[int] = pa.Field(ge=0)

    Config = _CanonicalConfig


class PickShares(pa.DataFrameModel):
    """The share of ESPN players who pick each team, and their mean confidence."""

    game_id: Series[str]
    team: Series[str]
    pick_share: Series[float] = pa.Field(ge=0, le=1)
    mean_confidence: Series[float] = pa.Field(nullable=True, ge=0)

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
        The validated table, with coerced column types.

    Raises:
        pandera.errors.SchemaErrors: If the table breaks the schema.
    """
    return SCHEMAS[name].validate(table, lazy=True)
