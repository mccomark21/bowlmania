"""The Protocol that every win-probability model follows."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    import pandas as pd


@runtime_checkable
class WinProbabilityModel(Protocol):
    """A model that gives the probability that the home team wins each game."""

    def fit(self, features: pd.DataFrame, results: pd.DataFrame) -> Self:
        """Fit the model on past games.

        Args:
            features: One row for each game, with a ``game_id`` column.
            results: A canonical results table for the same games.

        Returns:
            The fitted model.
        """
        ...

    def predict_proba(self, features: pd.DataFrame) -> pd.Series[float]:
        """Return the home-team win probability for each game, indexed by ``game_id``.

        Args:
            features: One row for each game, with a ``game_id`` column.

        Returns:
            Probabilities from 0 to 1.
        """
        ...
