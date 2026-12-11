"""Read and write canonical tables. Both directions validate the table.

Use these helpers for every canonical table in ``interim/``. Do not call
``to_parquet`` or ``read_parquet`` on a canonical table anywhere else.
The bytes go through ``bowlmania.storage``, so the data root can be local or S3.
"""

from __future__ import annotations

import io
from typing import TYPE_CHECKING

import pandas as pd

from bowlmania import schema, storage

if TYPE_CHECKING:
    from upath import UPath


def table_path(name: schema.TableName, season: int, source: str) -> UPath:
    """Return the interim path of one canonical table from one source.

    Args:
        name: The canonical table name.
        season: The season year.
        source: The source name.

    Returns:
        The path ``<root>/interim/<season>/<name>__<source>.parquet``.
    """
    storage.raw_dir(source, season)  # Checks the source name and the season.
    return storage.interim_dir(season) / f"{name}__{source}.parquet"


def write_table(name: schema.TableName, table: pd.DataFrame, season: int, source: str) -> UPath:
    """Validate one canonical table, then write it.

    Args:
        name: The canonical table name.
        table: The table to write.
        season: The season year.
        source: The source name.

    Returns:
        The path of the written file.

    Raises:
        pandera.errors.SchemaErrors: If the table breaks the schema. The function writes no file.
    """
    valid = schema.validate(name, table)
    buffer = io.BytesIO()
    valid.to_parquet(buffer, index=False)
    return storage.write_file(table_path(name, season, source), buffer.getvalue())


def read_table(name: schema.TableName, season: int, source: str) -> pd.DataFrame:
    """Read one canonical table, then validate it.

    Args:
        name: The canonical table name.
        season: The season year.
        source: The source name.

    Returns:
        The validated table.

    Raises:
        pandera.errors.SchemaErrors: If the file breaks the schema.
    """
    data = storage.read_file(table_path(name, season, source))
    return schema.validate(name, pd.read_parquet(io.BytesIO(data)))
