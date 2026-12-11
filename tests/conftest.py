import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from upath import UPath

from bowlmania import storage


@pytest.fixture(params=["local", "memory"])
def data_root(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[UPath]:
    """Set the data root to a local tmp dir or to an fsspec ``memory://`` root."""
    if request.param == "local":
        root = UPath(tmp_path)
    else:
        root = UPath(f"memory://bowlmania-test-{uuid.uuid4().hex}")
    monkeypatch.setenv(storage.DATA_ROOT_ENV, str(root))
    yield root
    if request.param == "memory" and root.exists():
        root.rmdir(recursive=True)
