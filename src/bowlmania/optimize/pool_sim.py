"""Assign confidence points to maximize the chance to win a pool. Stub.

The plan: simulate opponents from ESPN pick shares, simulate game results
from the model, and search for the pick sheet that wins most often.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def optimize_pool_win(
    win_proba: pd.Series[float],
    pick_shares: pd.DataFrame,
    pool_size: int,
    n_sims: int,
    seed: int,
) -> pd.DataFrame:
    """Return the pick sheet with the highest simulated chance to win the pool.

    Args:
        win_proba: The home win probability for each game, indexed by ``game_id``.
        pick_shares: A canonical pick_shares table.
        pool_size: The number of entries in the pool, this entry included.
        n_sims: The number of Monte Carlo simulations.
        seed: The random seed.

    Returns:
        One row for each game with the picked team and its confidence points.
    """
    raise NotImplementedError
