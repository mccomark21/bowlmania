"""Assign confidence points to maximize expected points. Stub."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def optimize_expected_points(win_proba: pd.Series[float]) -> pd.DataFrame:
    """Pick a winner for each game and assign confidence points.

    Args:
        win_proba: The home win probability for each game, indexed by ``game_id``.

    Returns:
        One row for each game with the picked team and its confidence points.
    """
    raise NotImplementedError
