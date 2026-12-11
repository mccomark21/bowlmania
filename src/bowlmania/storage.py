"""Resolve the data root, build paths inside it, and read and write data files.

The data root is a URL from the ``BOWLMANIA_DATA_ROOT`` environment variable.
If the variable is not set, the root is ``data/`` in the current directory.
The root can be a local path, a ``memory://`` URL, or an ``s3://bucket/prefix`` URL.
An ``s3://`` root needs the ``s3`` extra: ``uv sync --extra s3``.

Layout under the data root. The same keys are the S3 prefixes:

- ``raw/<source>/<season>/``: files as each source delivers them.
- ``interim/<season>/``: canonical tables before features.
- ``processed/<season>/``: features, predictions, and picks.

Only this module and ``bowlmania.tables`` read or write data files.
A lint rule and ``tests/test_data_io.py`` enforce this rule.
"""

from __future__ import annotations

import os

from upath import UPath

DATA_ROOT_ENV = "BOWLMANIA_DATA_ROOT"
DEFAULT_DATA_ROOT = "data"
MIN_SEASON = 2000
MAX_SEASON = 2100
_LOCAL_PROTOCOLS = frozenset({"", "file", "local"})


def data_root() -> UPath:
    """Return the data root.

    Returns:
        The path or URL in ``BOWLMANIA_DATA_ROOT``, or ``data/`` when the variable is not set
        or empty.
    """
    value = os.environ.get(DATA_ROOT_ENV, "").strip()
    return UPath(value or DEFAULT_DATA_ROOT)


def _check_season(season: int) -> None:
    if not MIN_SEASON <= season <= MAX_SEASON:
        msg = f"Season {season} is not valid. Use a year from {MIN_SEASON} to {MAX_SEASON}."
        raise ValueError(msg)


def raw_dir(source: str, season: int) -> UPath:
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


def interim_dir(season: int) -> UPath:
    """Return the interim directory for one season.

    Args:
        season: The season year.

    Returns:
        The path ``<root>/interim/<season>``.
    """
    _check_season(season)
    return data_root() / "interim" / str(season)


def processed_dir(season: int) -> UPath:
    """Return the processed directory for one season.

    Args:
        season: The season year.

    Returns:
        The path ``<root>/processed/<season>``.
    """
    _check_season(season)
    return data_root() / "processed" / str(season)


def write_file(path: UPath, data: bytes) -> UPath:
    """Write one data file. Make the parent directory first on a local root.

    An object store such as S3 has no directories, so the function makes none there.

    Args:
        path: The path of the file, from a helper in this module.
        data: The file contents.

    Returns:
        The path of the written file.
    """
    if path.protocol in _LOCAL_PROTOCOLS:
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def read_file(path: UPath) -> bytes:
    """Read one data file.

    Args:
        path: The path of the file, from a helper in this module.

    Returns:
        The file contents.
    """
    return path.read_bytes()
