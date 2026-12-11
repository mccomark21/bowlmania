"""The interface that every source adapter follows.

The data sources are not chosen yet. This module holds only the interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from bowlmania import schema, storage

if TYPE_CHECKING:
    from pathlib import Path

    import pandas as pd


class SourceAdapter(ABC):
    """Fetch data from one source and write canonical tables.

    A subclass sets ``name`` and the ``tables`` it supplies, and implements
    ``fetch`` and ``to_canonical``. The ``ingest`` method validates each table
    before it writes the table. An adapter must not write any other file.
    """

    name: str
    tables: tuple[schema.TableName, ...]

    @abstractmethod
    def fetch(self, season: int) -> None:
        """Download raw files for one season into ``storage.raw_dir(self.name, season)``."""

    @abstractmethod
    def to_canonical(self, season: int) -> dict[schema.TableName, pd.DataFrame]:
        """Read the raw files for one season and return the canonical tables."""

    def ingest(self, season: int) -> list[Path]:
        """Fetch, convert, validate, and write the canonical tables for one season.

        Args:
            season: The season year.

        Returns:
            The paths of the written tables.

        Raises:
            ValueError: If the adapter returns a table that it does not declare in ``tables``.
        """
        self.fetch(season)
        frames = self.to_canonical(season)
        out_dir = storage.interim_dir(season)
        out_dir.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []
        for table_name, frame in frames.items():
            if table_name not in self.tables:
                msg = f"Adapter {self.name!r} returned table {table_name!r}. Add it to tables."
                raise ValueError(msg)
            valid = schema.validate(table_name, frame)
            path = out_dir / f"{table_name}__{self.name}.parquet"
            valid.to_parquet(path, index=False)
            written.append(path)
        return written
