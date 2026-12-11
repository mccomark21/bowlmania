"""Metrics for win probabilities and pick sheets. Stubs."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def brier_score(win_proba: pd.Series[float], home_won: pd.Series[bool]) -> float:
    """Return the mean squared error of the probabilities. Not implemented yet."""
    raise NotImplementedError


def log_loss(win_proba: pd.Series[float], home_won: pd.Series[bool]) -> float:
    """Return the mean negative log-likelihood. Not implemented yet."""
    raise NotImplementedError


def confidence_points(picks: pd.DataFrame, results: pd.DataFrame) -> int:
    """Return the confidence points that a pick sheet earned. Not implemented yet."""
    raise NotImplementedError
