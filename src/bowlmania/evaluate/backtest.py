"""Backtest harness. Stub.

Each backtest run adds one row to ``docs/research/results.csv``.
"""

from __future__ import annotations

from dataclasses import dataclass

RESULTS_COLUMNS = (
    "run_date",
    "season",
    "model",
    "optimizer",
    "brier",
    "log_loss",
    "points",
    "pool_rank",
    "notes",
)


@dataclass(frozen=True)
class BacktestRow:
    """One row of ``docs/research/results.csv``."""

    run_date: str
    season: int
    model: str
    optimizer: str
    brier: float
    log_loss: float
    points: int
    pool_rank: int | None
    notes: str


def run_backtest(season: int, model: str, optimizer: str) -> BacktestRow:
    """Run one model and one optimizer on a past season. Not implemented yet."""
    raise NotImplementedError
