"""Find data I/O that ruff rule TID251 cannot see, in each non-test file that ruff lints.

TID251 bans modules and functions. It cannot see a method call on a DataFrame,
a dynamic import, or a dynamic attribute. This test fails on:

- a ``DataFrame.to_<format>`` or ``savefig`` call with a positional argument or a path keyword,
- any ``__import__(...)`` call,
- any ``getattr`` call whose attribute name is not a constant.
"""

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ALLOWED = frozenset({"src/bowlmania/storage.py", "src/bowlmania/tables.py"})
WRITERS = frozenset(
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
        "savefig",
    }
)
PATH_KEYWORDS = frozenset({"path", "path_or_buf", "buf", "excel_writer", "con", "fname"})


def _files() -> list[Path]:
    """Return the files that ruff lints, except tests. Ruff is the one source of truth."""
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--show-files"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    files = [Path(line.strip()) for line in result.stdout.splitlines() if line.strip()]
    return sorted(
        path
        for path in files
        if path.suffix in {".py", ".ipynb"} and path.relative_to(REPO_ROOT).parts[0] != "tests"
    )


def _source(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".ipynb":
        return text
    cells = json.loads(text).get("cells", [])
    lines: list[str] = []
    for cell in cells:
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", [])
        cell_text = source if isinstance(source, str) else "".join(source)
        # Magic lines are not Python. The pre-commit hook bans the shell magics.
        lines.extend(line for line in cell_text.splitlines() if line.lstrip()[:1] not in {"%", "!"})
    return "\n".join(lines)


def find_io(code: str) -> list[str]:
    """Return one entry for each banned call in the code."""
    found: list[str] = []
    for node in ast.walk(ast.parse(code)):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in WRITERS:
            if node.args or any(k.arg in PATH_KEYWORDS for k in node.keywords):
                found.append(f"{node.lineno}: .{func.attr}() with a path")
        elif isinstance(func, ast.Name) and func.id == "__import__":
            found.append(f"{node.lineno}: __import__()")
        elif (
            isinstance(func, ast.Name)
            and func.id == "getattr"
            and (len(node.args) < 2 or not isinstance(node.args[1], ast.Constant))
        ):
            found.append(f"{node.lineno}: getattr() with a dynamic name")
    return found


def test_scan_covers_src() -> None:
    assert REPO_ROOT / "src" / "bowlmania" / "storage.py" in _files()


@pytest.mark.parametrize("path", _files(), ids=lambda p: p.name)
def test_no_hidden_data_io(path: Path) -> None:
    key = path.relative_to(REPO_ROOT).as_posix()
    if key in ALLOWED:
        return
    found = find_io(_source(path))
    assert not found, f"Use bowlmania.storage or bowlmania.tables in {key}: {found}"


@pytest.mark.parametrize(
    "code",
    [
        'frame.to_parquet("data/x.parquet")',
        'frame.to_csv(path_or_buf="x.csv")',
        'frame.to_pickle(path="x.pkl")',
        'frame.to_json("x.json")',
        'frame.to_excel(excel_writer="x.xlsx")',
        "frame.to_sql('t', con=engine)",
        '__import__("pandas")',
        'getattr(pd, "read_" + "parquet")',
        "getattr(pd, name)",
        'plt.savefig("data/fig.png")',
        'figure.savefig(fname="data/fig.png")',
    ],
)
def test_checker_finds_hidden_io(code: str) -> None:
    assert find_io(code)


@pytest.mark.parametrize(
    "code",
    ["frame.to_parquet(index=False)", "frame.to_dict()", 'getattr(obj, "name")'],
)
def test_checker_allows_safe_calls(code: str) -> None:
    assert not find_io(code)
