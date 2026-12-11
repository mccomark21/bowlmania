"""The interface that every source adapter follows.

The data sources are not chosen yet. This module holds only the interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, final

from bowlmania import schema, tables

if TYPE_CHECKING:
    import pandas as pd
    from upath import UPath


class SourceAdapter(ABC):
    """Fetch data from one source and write canonical tables.

    A subclass sets ``name`` and the ``tables`` it supplies, and implements
    ``fetch`` and ``to_canonical``. A subclass must not override ``ingest``.
    ``ingest`` is the only path that writes, and it validates every table.
    """

    name: str
    tables: tuple[schema.TableName, ...]

    @abstractmethod
    def fetch(self, season: int) -> None:
        """Download raw files for one season into ``storage.raw_dir(self.name, season)``.

        Write each file with ``storage.write_file``.
        """

    @abstractmethod
    def to_canonical(self, season: int) -> dict[schema.TableName, pd.DataFrame]:
        """Read the raw files for one season and return the canonical tables."""

    @final
    def ingest(self, season: int) -> list[UPath]:
        """Fetch, convert, validate, and write the canonical tables for one season.

        The method validates every table before it writes any table.

        Args:
            season: The season year.

        Returns:
            The paths of the written tables.

        Raises:
            ValueError: If the returned tables are not the same as the declared ``tables``.
            pandera.errors.SchemaErrors: If a table breaks its schema.
        """
        self.fetch(season)
        frames = self.to_canonical(season)
        missing = set(self.tables) - set(frames)
        extra = set(frames) - set(self.tables)
        if missing or extra:
            msg = (
                f"Adapter {self.name!r} returned the wrong tables. "
                f"Missing: {sorted(missing)}. Not declared: {sorted(extra)}."
            )
            raise ValueError(msg)
        valid = {name: schema.validate(name, frames[name]) for name in self.tables}
        return [tables.write_table(name, valid[name], season, self.name) for name in self.tables]
