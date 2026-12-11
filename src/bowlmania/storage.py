"""Resolve the data root and build paths inside it.

The data root comes from the ``BOWLMANIA_DATA_ROOT`` environment variable.
If the variable is not set, the root is ``data/`` in the current directory.
This module holds no S3 code. S3 support comes in a later change.

Layout under the data root:

- ``raw/<source>/<season>/``: files as each source delivers them.
- ``interim/<season>/``: canonical tables before features.
- ``processed/<season>/``: features, predictions, and picks.
"""

from __future__ import annotations

import os
from pathlib import Path

DATA_ROOT_ENV = "BOWLMANIA_DATA_ROOT"
DEFAULT_DATA_ROOT = Path("data")
MIN_SEASON = 2000
MAX_SEASON = 2100


def data_root() -> Path:
    """Return the data root.

    Returns:
        The path in ``BOWLMANIA_DATA_ROOT``, or ``data/`` when the variable is not set or empty.
    """
    value = os.environ.get(DATA_ROOT_ENV, "").strip()
    return Path(value) if value else DEFAULT_DATA_ROOT


def _check_season(season: int) -> None:
    if not MIN_SEASON <= season <= MAX_SEASON:
        msg = f"Season {season} is not valid. Use a year from {MIN_SEASON} to {MAX_SEASON}."
        raise ValueError(msg)


def raw_dir(source: str, season: int) -> Path:
    """Return the raw directory for one source and one season.

    Args:
        source: The source name, such as ``espn``.
        season: The season year.

    Returns:
        The path ``<root>/raw/<source>/<season>``.

    Raises:
        ValueError: If the source name is empty, ``.``, ``..``, or holds a path separator,
            or if the season is not valid.
    """
    if source in {"", ".", ".."} or "/" in source or "\\" in source:
        msg = f"Source name {source!r} is not valid. Use one name with no path separator."
        raise ValueError(msg)
    _check_season(season)
    return data_root() / "raw" / source / str(season)


def interim_dir(season: int) -> Path:
    """Return the interim directory for one season.

    Args:
        season: The season year.

    Returns:
        The path ``<root>/interim/<season>``.
    """
    _check_season(season)
    return data_root() / "interim" / str(season)


def processed_dir(season: int) -> Path:
    """Return the processed directory for one season.

    Args:
        season: The season year.

    Returns:
        The path ``<root>/processed/<season>``.
    """
    _check_season(season)
    return data_root() / "processed" / str(season)
