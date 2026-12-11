import pandas as pd
import pandera.errors
import pytest

from bowlmania import schema


def _good_tables() -> dict[schema.TableName, pd.DataFrame]:
    return {
        "games": pd.DataFrame(
            {
                "season": [2026],
                "game_id": ["g1"],
                "bowl_name": ["Rose Bowl"],
                "kickoff_utc": [pd.Timestamp("2027-01-01T22:00:00")],
                "home_team": ["Team A"],
                "away_team": ["Team B"],
                "neutral_site": [True],
            }
        ),
        "lines": pd.DataFrame(
            {
                "game_id": ["g1"],
                "provider": ["book"],
                "spread_home": [-3.5],
                "total": [51.5],
                "moneyline_home": [-160.0],
                "moneyline_away": [140.0],
            }
        ),
        "ratings": pd.DataFrame(
            {"season": [2026], "team": ["Team A"], "system": ["sys"], "rating": [12.3]}
        ),
        "results": pd.DataFrame({"game_id": ["g1"], "home_points": [24], "away_points": [17]}),
        "pick_shares": pd.DataFrame(
            {
                "game_id": ["g1", "g1"],
                "team": ["Team A", "Team B"],
                "pick_share": [0.7, 0.3],
                "mean_confidence": [20.0, 10.0],
            }
        ),
    }


# One bad change for each table. Each change must make validation fail.
_BAD_CHANGES: dict[schema.TableName, tuple[str, int | float | str]] = {
    "games": ("season", 26),
    "lines": ("total", -1.0),
    "ratings": ("rating", "not a number"),
    "results": ("home_points", -7),
    "pick_shares": ("pick_share", 1.5),
}


def test_every_table_has_a_schema() -> None:
    assert set(schema.SCHEMAS) == set(_good_tables())


@pytest.mark.parametrize("name", list(_BAD_CHANGES))
def test_good_table_passes(name: schema.TableName) -> None:
    schema.validate(name, _good_tables()[name])


@pytest.mark.parametrize("name", list(_BAD_CHANGES))
def test_bad_value_fails(name: schema.TableName) -> None:
    table = _good_tables()[name]
    column, value = _BAD_CHANGES[name]
    table[column] = value
    with pytest.raises(pandera.errors.SchemaErrors):
        schema.validate(name, table)


@pytest.mark.parametrize("name", list(_BAD_CHANGES))
def test_missing_column_fails(name: schema.TableName) -> None:
    table = _good_tables()[name]
    table = table.drop(columns=[table.columns[0]])
    with pytest.raises(pandera.errors.SchemaErrors):
        schema.validate(name, table)


@pytest.mark.parametrize("name", list(_BAD_CHANGES))
def test_extra_column_fails(name: schema.TableName) -> None:
    table = _good_tables()[name]
    table["unexpected"] = 1
    with pytest.raises(pandera.errors.SchemaErrors):
        schema.validate(name, table)
