"""Shared fixtures and a runtime check on data file I/O.

The audit hook fails any ``open`` of a file under a local data root, unless the
call comes from ``bowlmania/storage.py`` or ``bowlmania/tables.py``.
"""

import inspect
import os
import re
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import unquote, urlparse

import pytest
from upath import UPath

from bowlmania import storage

_ALLOWED_FILES = frozenset(
    str(Path(storage.__file__).resolve().parent / name) for name in ("storage.py", "tables.py")
)


class DataIOError(RuntimeError):
    """Code outside storage.py and tables.py opened a file under the data root."""


def _local_root() -> str | None:
    value = os.environ.get(storage.DATA_ROOT_ENV, "").strip() or storage.DEFAULT_DATA_ROOT
    # Do not build a UPath here. The hook runs inside imports, and UPath can import modules.
    if value.startswith("file://"):
        value = unquote(urlparse(value).path)
        if re.match(r"^/[A-Za-z]:", value):
            value = value[1:]
    elif "://" in value:
        return None
    return os.path.normcase(os.path.abspath(value))  # noqa: PTH100 -- The hook needs a str.


def _called_from_storage() -> bool:
    frame = inspect.currentframe()
    while frame is not None:
        if os.path.normcase(frame.f_code.co_filename) in _NORMALIZED_ALLOWED:
            return True
        frame = frame.f_back
    return False


_NORMALIZED_ALLOWED = frozenset(os.path.normcase(name) for name in _ALLOWED_FILES)
_hook_state = {"busy": False}


def _audit(event: str, args: tuple[object, ...]) -> None:
    if event != "open" or _hook_state["busy"] or not args:
        return
    target = args[0]
    if not isinstance(target, str | Path):
        return
    _hook_state["busy"] = True
    try:
        root = _local_root()
        if root is None:
            return
        path = os.path.normcase(os.path.abspath(str(target)))  # noqa: PTH100 -- The hook needs a str.
        if (path == root or path.startswith(root + os.sep)) and not _called_from_storage():
            msg = f"Open {path} only through bowlmania.storage or bowlmania.tables."
            raise DataIOError(msg)
    finally:
        _hook_state["busy"] = False


sys.addaudithook(_audit)


@pytest.fixture(params=["local", "memory"])
def data_root(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[UPath]:
    """Set the data root to a local tmp dir or to an fsspec ``memory://`` root."""
    if request.param == "local":
        root = UPath(tmp_path / "data")
    else:
        root = UPath(f"memory://bowlmania-test-{uuid.uuid4().hex}")
    monkeypatch.setenv(storage.DATA_ROOT_ENV, str(root))
    yield root
    if request.param == "memory" and root.exists():
        root.rmdir(recursive=True)
