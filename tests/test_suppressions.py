"""Each lint or type suppression must state a reason on the same line."""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SUPPRESSION = re.compile(r"#\s*(noqa|pyright:\s*ignore|type:\s*ignore)\b")
WITH_REASON = re.compile(r"#\s*(noqa|pyright:\s*ignore|type:\s*ignore)\S*.*\s--\s+\S")


def _python_files() -> list[Path]:
    return sorted(
        [*REPO_ROOT.joinpath("src").rglob("*.py"), *REPO_ROOT.joinpath("tests").rglob("*.py")]
    )


@pytest.mark.parametrize("path", _python_files(), ids=lambda p: p.name)
def test_suppression_has_a_reason(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    bad = [
        f"{path.name}:{number}"
        for number, line in enumerate(text.splitlines(), start=1)
        if SUPPRESSION.search(line)
        and not WITH_REASON.search(line)
        and "SUPPRESSION" not in line
        and "WITH_REASON" not in line
    ]
    assert not bad, f"Add ' -- <reason>' after each suppression: {bad}"
