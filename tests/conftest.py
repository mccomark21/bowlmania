"""Shared fixtures and runtime checks on data file I/O.

Code outside ``bowlmania/storage.py`` and ``bowlmania/tables.py`` must not do data I/O.
These checks fail a test when it does:

- An audit hook fails an ``open`` of a file under a local data root.
- The same hook fails every ``sqlite3.connect``.
- Patched pandas ``read_*`` functions and ``DataFrame.to_*`` methods fail when they get
  a path. Pyarrow opens these paths in native code, so the audit hook cannot see them.

Tests must not use the network. The audit hook fails a ``socket.connect`` and a
``socket.getaddrinfo`` to any host that is not a loopback host. The moto S3 server in
``test_s3.py`` runs on 127.0.0.1, so it still works.
"""

import functools
import inspect
import ipaddress
import os
import re
import sys
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, cast
from urllib.parse import unquote, urlparse

import pandas as pd
import pytest
from upath import UPath

from bowlmania import storage

_ALLOWED_FILES = frozenset(
    str(Path(storage.__file__).resolve().parent / name) for name in ("storage.py", "tables.py")
)


_PATH_KEYWORDS = (
    "path",
    "path_or_buf",
    "buf",
    "excel_writer",
    "con",
    "filepath_or_buffer",
    "io",
    "source",
)
_WRITER_NAMES = frozenset(
    {
        "to_clipboard",
        "to_csv",
        "to_excel",
        "to_feather",
        "to_hdf",
        "to_html",
        "to_json",
        "to_latex",
        "to_markdown",
        "to_orc",
        "to_parquet",
        "to_pickle",
        "to_sql",
        "to_stata",
        "to_string",
        "to_xml",
    }
)


class DataIOError(RuntimeError):
    """Code outside storage.py and tables.py opened a file under the data root."""


class NetworkBlockedError(RuntimeError):
    """A test tried to open a network connection to a host that is not a loopback host."""


def _is_loopback(host: object) -> bool:
    if host is None or host in {"", "localhost"}:
        return True
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if not isinstance(host, str):
        return False
    try:
        return ipaddress.ip_address(host.split("%", 1)[0]).is_loopback
    except ValueError:
        return False


def _check_network(event: str, args: tuple[object, ...]) -> None:
    if event == "socket.getaddrinfo" and args:
        host = args[0]
    elif event == "socket.connect" and len(args) > 1:
        address = args[1]
        if not isinstance(address, tuple):
            return  # A Unix socket path is local.
        host = cast("tuple[object, ...]", address)[0]
    else:
        return
    if not _is_loopback(host):
        msg = f"Tests must not use the network. Blocked {event} to {host!r}."
        raise NetworkBlockedError(msg)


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
    _check_network(event, args)
    if event == "sqlite3.connect" and not _called_from_storage():
        msg = "Connect to a database only through bowlmania.storage or bowlmania.tables."
        raise DataIOError(msg)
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

_PANDAS_READERS = tuple(name for name in dir(pd) if name.startswith("read_"))
_PANDAS_WRITERS = tuple(
    name for name in dir(pd.DataFrame) if name.startswith("to_") and name in _WRITER_NAMES
)


def _guard(name: str, original: Callable[..., Any], path_index: int) -> Callable[..., Any]:
    @functools.wraps(original)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        target = args[path_index] if len(args) > path_index else None
        target = next((kwargs[k] for k in _PATH_KEYWORDS if kwargs.get(k) is not None), target)
        is_path = isinstance(target, str | os.PathLike)
        if is_path and not _called_from_storage():
            msg = f"Call {name} with a path only in bowlmania.storage or bowlmania.tables."
            raise DataIOError(msg)
        return original(*args, **kwargs)

    return wrapper


def _patch_pandas() -> None:
    for name in _PANDAS_READERS:
        original = getattr(pd, name)
        wrapped = _guard(f"pandas.{name}", original, 0)
        # Patch each pandas module that holds the function, such as pandas.io.parsers.
        for module_name, module in list(sys.modules.items()):
            if (
                module_name.partition(".")[0] == "pandas"
                and getattr(module, name, None) is original
            ):
                setattr(module, name, wrapped)
    for name in _PANDAS_WRITERS:
        # Index 1: args[0] is the DataFrame.
        setattr(pd.DataFrame, name, _guard(f"DataFrame.{name}", getattr(pd.DataFrame, name), 1))


_patch_pandas()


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


@pytest.fixture(autouse=True)
def no_api_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove each API key from the environment, so that no test can use a real key."""
    monkeypatch.delenv("CFBD_API_KEY", raising=False)
