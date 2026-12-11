"""Baseline model: convert the betting spread to a win probability. Stub."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

if TYPE_CHECKING:
    import pandas as pd


class SpreadBaseline:
    """Map the home spread to a home win probability.

    The mapping is not chosen yet. The data research step will choose it.
    """

    def fit(self, features: pd.DataFrame, results: pd.DataFrame) -> Self:
        """Fit the spread-to-probability mapping. Not implemented yet."""
        raise NotImplementedError

    def predict_proba(self, features: pd.DataFrame) -> pd.Series[float]:
        """Return home win probabilities. Not implemented yet."""
        raise NotImplementedError
