"""Prove the network guards: the test-time block, the ruff ban, and the HTTP module scope."""

import ast
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from bowlmania.sources import cfbd, http
from tests.conftest import NetworkBlockedError

REPO_ROOT = Path(__file__).resolve().parents[1]
HTTP_MODULE = REPO_ROOT / "src" / "bowlmania" / "sources" / "http.py"
BANNED_HTTP_IMPORTS = (
    "import urllib.request",
    "from urllib.request import urlopen",
    "import http.client",
    "import socket",
    "import requests",
    "import httpx",
    "import urllib3",
    "import aiohttp",
    "import cfbd",
)
HTTP_MODULE_IMPORTS = frozenset(
    {"__future__", "http.client", "collections.abc", "dataclasses", "urllib.parse"}
)


def test_block_stops_a_connection_to_a_public_address() -> None:
    # 192.0.2.1 is a documentation address (RFC 5737). The hook blocks before any packet.
    with pytest.raises(NetworkBlockedError):
        socket.create_connection(("192.0.2.1", 443), timeout=1)


def test_block_stops_a_dns_lookup() -> None:
    with pytest.raises(NetworkBlockedError):
        socket.getaddrinfo("api.collegefootballdata.com", 443)


def test_block_stops_the_http_module() -> None:
    with pytest.raises(NetworkBlockedError):
        http.get(f"{cfbd.BASE_URL}/games?year=2024", {})


def test_block_allows_loopback() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        with socket.create_connection(server.getsockname(), timeout=1):
            pass


def test_http_module_rejects_plain_http() -> None:
    with pytest.raises(ValueError, match="https"):
        http.get("http://api.collegefootballdata.com/games", {})


def _ruff_codes(source: str, filename: str) -> str:
    result = subprocess.run(  # noqa: S603 -- Each argument is a constant from this test file.
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--select",
            "TID251",
            "--stdin-filename",
            filename,
            "-",
        ],
        cwd=REPO_ROOT,
        input=source,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout


@pytest.mark.parametrize("line", BANNED_HTTP_IMPORTS)
def test_ruff_bans_http_modules_outside_the_http_module(line: str) -> None:
    assert "TID251" in _ruff_codes(f"{line}\n", "src/bowlmania/sources/cfbd.py")


def test_ruff_allows_http_modules_in_the_http_module() -> None:
    assert "TID251" not in _ruff_codes("import http.client\n", "src/bowlmania/sources/http.py")


def test_http_module_imports_only_what_it_needs() -> None:
    # Ruff does not apply TID251 to http.py, so this test keeps file I/O out of it.
    tree = ast.parse(HTTP_MODULE.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    assert names <= HTTP_MODULE_IMPORTS, sorted(names - HTTP_MODULE_IMPORTS)
