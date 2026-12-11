"""Only ``storage.py`` and ``tables.py`` read or write data files.

Ruff rule TID251 bans functions such as ``pandas.read_parquet``. Ruff cannot see a method
call on an object, such as ``frame.to_parquet(...)`` or ``path.write_text(...)``, or the
builtin ``open``. This test finds those calls in the syntax tree.
"""

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

BANNED_FUNCTIONS = frozenset({"open"})
BANNED_METHODS = frozenset(
    {
        "open",
        "read_bytes",
        "read_text",
        "write_bytes",
        "write_text",
        "touch",
        "to_csv",
        "to_excel",
        "to_feather",
        "to_json",
        "to_parquet",
        "to_pickle",
    }
)

# Each file here can do direct file I/O. Each entry states the reason.
ALLOWED = {
    "src/bowlmania/storage.py": "The data I/O module.",
    "src/bowlmania/tables.py": "The canonical table I/O module.",
    "src/bowlmania/season.py": "Reads seasons/<year>/season.toml, a repo config file, not data.",
    "tests/test_data_io.py": "Reads source files to check them.",
    "tests/test_suppressions.py": "Reads source files to check them.",
    "tests/test_season.py": "Writes test season.toml files to a tmp dir.",
    "tests/test_schema.py": "Reads the header of docs/research/results.csv.",
    "tests/test_interfaces.py": "Makes the bytes of a bad table to test read validation.",
}


def _python_files() -> list[Path]:
    return sorted(
        [*REPO_ROOT.joinpath("src").rglob("*.py"), *REPO_ROOT.joinpath("tests").rglob("*.py")]
    )


def _file_io_calls(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id in BANNED_FUNCTIONS:
            found.append(f"{node.lineno}: {func.id}()")
        elif isinstance(func, ast.Attribute) and func.attr in BANNED_METHODS:
            found.append(f"{node.lineno}: .{func.attr}()")
    return found


@pytest.mark.parametrize("path", _python_files(), ids=lambda p: p.name)
def test_data_io_only_in_storage_modules(path: Path) -> None:
    key = path.relative_to(REPO_ROOT).as_posix()
    if key in ALLOWED:
        pytest.skip(ALLOWED[key])
    found = _file_io_calls(ast.parse(path.read_text(encoding="utf-8")))
    assert not found, f"Use bowlmania.storage or bowlmania.tables for file I/O in {key}: {found}"


@pytest.mark.parametrize(
    "code",
    ["open('x')", "frame.to_parquet('x')", "path.write_text('x')", "Path('x').read_bytes()"],
)
def test_checker_finds_file_io(code: str) -> None:
    assert _file_io_calls(ast.parse(code))


def test_allowed_files_exist() -> None:
    missing = [key for key in ALLOWED if not REPO_ROOT.joinpath(key).is_file()]
    assert not missing, f"Remove these entries from ALLOWED: {missing}"
