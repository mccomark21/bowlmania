from pathlib import Path

import pandas as pd
import pandera.errors
import pytest

from bowlmania import schema
from bowlmania.evaluate.backtest import RESULTS_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[1]


def _good_tables() -> dict[schema.TableName, pd.DataFrame]:
    return {
        "games": pd.DataFrame(
            {
                "season": [2026],
                "game_id": ["g1"],
                "bowl_name": ["Rose Bowl"],
                "kickoff_utc": [pd.Timestamp("2027-01-01T22:00:00Z")],
                "home_team": ["Team A"],
                "away_team": ["Team B"],
                "neutral_site": [True],
                "playoff": [False],
            }
        ),
        "lines": pd.DataFrame(
            {
                "game_id": ["g1"],
                "provider": ["book"],
                "spread_home": [-3.5],
                "spread_home_open": [-3.0],
                "total": [51.5],
                "total_open": [50.5],
                "moneyline_home": [-160.0],
                "moneyline_away": [140.0],
            }
        ),
        "ratings": pd.DataFrame(
            {
                "season": [2026],
                "team": ["Team A"],
                "system": ["sys"],
                "snapshot": ["pre_bowl"],
                "rating": [12.3],
            }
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


def _fails(name: schema.TableName, table: pd.DataFrame) -> None:
    with pytest.raises(pandera.errors.SchemaErrors):
        schema.validate(name, table)


# One bad change for each table. Each change must make validation fail.
_BAD_CHANGES: dict[schema.TableName, tuple[str, int | float | str]] = {
    "games": ("season", 1999),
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
    _fails(name, table)


@pytest.mark.parametrize("name", list(_BAD_CHANGES))
def test_missing_column_fails(name: schema.TableName) -> None:
    table = _good_tables()[name]
    _fails(name, table.drop(columns=[table.columns[0]]))


@pytest.mark.parametrize("name", list(_BAD_CHANGES))
def test_extra_column_fails(name: schema.TableName) -> None:
    table = _good_tables()[name]
    table["unexpected"] = 1
    _fails(name, table)


def test_float_in_int_column_fails_with_no_lossy_cast() -> None:
    table = _good_tables()["results"]
    table["home_points"] = [24.7]
    _fails("results", table)


def test_string_in_bool_column_fails_with_no_lossy_cast() -> None:
    table = _good_tables()["games"]
    table["neutral_site"] = ["False"]
    _fails("games", table)


def test_naive_kickoff_fails() -> None:
    table = _good_tables()["games"]
    table["kickoff_utc"] = [pd.Timestamp("2027-01-01T22:00:00")]
    _fails("games", table)


def test_non_utc_kickoff_fails() -> None:
    table = _good_tables()["games"]
    table["kickoff_utc"] = [pd.Timestamp("2027-01-01T17:00:00", tz="America/New_York")]
    _fails("games", table)


def test_team_cannot_play_itself() -> None:
    table = _good_tables()["games"]
    table["away_team"] = ["Team A"]
    _fails("games", table)


@pytest.mark.parametrize(
    ("name", "column"),
    [("games", "game_id"), ("lines", "provider"), ("pick_shares", "team"), ("ratings", "system")],
)
def test_empty_id_fails(name: schema.TableName, column: str) -> None:
    table = _good_tables()[name]
    table[column] = ""
    _fails(name, table)


@pytest.mark.parametrize("name", ["lines", "ratings", "pick_shares"])
def test_duplicate_compound_key_fails(name: schema.TableName) -> None:
    table = _good_tables()[name]
    _fails(name, pd.concat([table, table], ignore_index=True))


def test_pick_shares_must_sum_to_one() -> None:
    table = _good_tables()["pick_shares"]
    table["pick_share"] = [0.7, 0.2]
    _fails("pick_shares", table)


def test_results_csv_header_matches_schema() -> None:
    path = REPO_ROOT / "docs" / "research" / "results.csv"
    header = path.read_text(encoding="utf-8").splitlines()[0].split(",")
    assert tuple(header) == RESULTS_COLUMNS
    assert tuple(schema.BacktestResults.to_schema().columns) == RESULTS_COLUMNS


def _results_row() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "run_date": ["2026-12-20"],
            "season": [2025],
            "model": ["spread_baseline"],
            "optimizer": ["expected_points"],
            "brier": [0.21],
            "log_loss": [0.61],
            "points": [512],
            "pool_rank": pd.array([3], dtype="Int64"),
            "notes": ["first run"],
        }
    )


def test_results_row_passes() -> None:
    schema.BacktestResults.validate(_results_row())


def test_bad_results_row_fails() -> None:
    row = _results_row()
    row["optimizer"] = ["guess"]
    with pytest.raises(pandera.errors.SchemaError):
        schema.BacktestResults.validate(row)


def test_unknown_rating_snapshot_fails() -> None:
    table = _good_tables()["ratings"]
    table["snapshot"] = ["week_5"]
    _fails("ratings", table)


def test_null_rating_snapshot_fails() -> None:
    table = _good_tables()["ratings"]
    table["snapshot"] = [None]
    _fails("ratings", table)


def test_string_in_playoff_column_fails_with_no_lossy_cast() -> None:
    table = _good_tables()["games"]
    table["playoff"] = ["False"]
    _fails("games", table)


def test_negative_opening_total_fails() -> None:
    table = _good_tables()["lines"]
    table["total_open"] = [-1.0]
    _fails("lines", table)


def test_string_in_opening_spread_fails() -> None:
    table = _good_tables()["lines"]
    table["spread_home_open"] = ["-3"]
    _fails("lines", table)


def test_null_opening_line_passes() -> None:
    table = _good_tables()["lines"]
    table["spread_home_open"] = [float("nan")]
    table["total_open"] = [float("nan")]
    schema.validate("lines", table)
