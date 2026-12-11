"""Resolve the data root, build data keys, and read and write data files.

The data root is a URL from the ``BOWLMANIA_DATA_ROOT`` environment variable.
If the variable is not set, the root is ``data/`` in the current directory.
The root can be a local path, a ``file://`` URL, a ``memory://`` URL, or an
``s3://bucket/prefix`` URL. An ``s3://`` root needs the ``s3`` extra: ``uv sync --extra s3``.

A key is a path relative to the data root, with ``/`` between the parts.
The same keys are the S3 keys under the prefix:

- ``raw/<source>/<season>/``: files as each source delivers them.
- ``interim/<season>/``: canonical tables before features.
- ``processed/<season>/``: features, predictions, and picks.

Only this module and ``bowlmania.tables`` read or write data files. No public function
takes a path from a caller. Ruff rule TID251 bans the I/O modules in every other module.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from upath import UPath

DATA_ROOT_ENV = "BOWLMANIA_DATA_ROOT"
DEFAULT_DATA_ROOT = "data"
MIN_SEASON = 2000
MAX_SEASON = 2100
_LOCAL_PROTOCOLS = frozenset({"", "file", "local"})
_PROTOCOL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_REPO_ROOT = Path(__file__).resolve().parents[2]
"""The repo root. This value assumes that the package runs from the repo (editable install)."""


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


def _check_part(name: str, value: str) -> None:
    if value in {"", ".", ".."} or "/" in value or "\\" in value:
        msg = f"{name} {value!r} is not valid. Use one name with no path separator."
        raise ValueError(msg)


def raw_dir(source: str, season: int) -> str:
    """Return the raw key prefix for one source and one season.

    Args:
        source: The source name, such as ``espn``.
        season: The season year.

    Returns:
        The key ``raw/<source>/<season>``.

    Raises:
        ValueError: If the source name is empty, ``.``, ``..``, or holds a path separator,
            or if the season is not valid.
    """
    _check_part("Source name", source)
    _check_season(season)
    return f"raw/{source}/{season}"


def interim_dir(season: int) -> str:
    """Return the interim key prefix for one season.

    Args:
        season: The season year.

    Returns:
        The key ``interim/<season>``.
    """
    _check_season(season)
    return f"interim/{season}"


def processed_dir(season: int) -> str:
    """Return the processed key prefix for one season.

    Args:
        season: The season year.

    Returns:
        The key ``processed/<season>``.
    """
    _check_season(season)
    return f"processed/{season}"


def _resolve(key: str) -> UPath:
    """Return the path of one key under the data root.

    Raises:
        ValueError: If the key is empty, absolute, or holds a protocol, or if a part of the key
            is empty or ends in ``.`` or a space.
    """
    parts = key.split("/")
    if (
        not key.strip()
        or key.startswith(("/", "\\"))
        or "\\" in key
        or _PROTOCOL.match(key)
        or any(not part or part.endswith((".", " ")) for part in parts)
    ):
        msg = f"Key {key!r} is not valid. Use a relative key such as 'raw/espn/2026/file.json'."
        raise ValueError(msg)
    return data_root().joinpath(*parts)


def write_file(key: str, data: bytes) -> str:
    """Write one data file under the data root.

    On a local root, the function makes the parent folders first.
    An object store such as S3 has no folders, so the function makes none there.

    Args:
        key: The key of the file, relative to the data root.
        data: The file contents.

    Returns:
        The key of the written file.

    Raises:
        ValueError: If the key is not valid.
    """
    path = _resolve(key)
    if path.protocol in _LOCAL_PROTOCOLS:
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return key


def read_file(key: str) -> bytes:
    """Read one data file under the data root.

    Args:
        key: The key of the file, relative to the data root.

    Returns:
        The file contents.

    Raises:
        ValueError: If the key is not valid.
    """
    return _resolve(key).read_bytes()


def file_exists(key: str) -> bool:
    """Return whether one data file exists under the data root.

    Args:
        key: The key of the file, relative to the data root.

    Returns:
        True if the file exists.

    Raises:
        ValueError: If the key is not valid.
    """
    return _resolve(key).is_file()


def read_env(name: str) -> str | None:
    """Return the value of one environment variable, such as an API key.

    ``os`` is banned outside this module, so every other module reads the environment here.

    Args:
        name: The name of the variable.

    Returns:
        The value with spaces removed from the two ends, or None when the variable is not set
        or is empty.
    """
    value = os.environ.get(name, "").strip()
    return value or None


def read_season_config(season: int) -> str:
    """Read ``seasons/<season>/season.toml`` from the repo. This file is config, not data.

    Args:
        season: The season year.

    Returns:
        The text of the file.

    Raises:
        ValueError: If the season is not valid.
    """
    _check_season(season)
    return (_REPO_ROOT / "seasons" / str(season) / "season.toml").read_text(encoding="utf-8")
