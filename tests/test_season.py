from pathlib import Path

import pydantic
import pytest

from bowlmania.season import load_season

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = REPO_ROOT / "seasons" / "2026" / "season.toml"


def test_season_template_is_valid() -> None:
    config = load_season(TEMPLATE)
    assert config.season == 2026


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('optimizer = "expected_points"', 'optimizer = "guess"'),
        ("size = 0", "size = -1"),
        ("season = 2026", 'season = "2026"'),
        ("tiebreaker = false", "tiebreaker = false\nextra = 1"),
    ],
)
def test_bad_season_file_fails(tmp_path: Path, old: str, new: str) -> None:
    text = TEMPLATE.read_text(encoding="utf-8")
    assert old in text
    path = tmp_path / "season.toml"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(pydantic.ValidationError):
        load_season(path)
