"""Command-line interface. ``ingest`` works. The other commands are stubs."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, cast

import pandera.errors
import typer

from bowlmania.sources.cfbd import CfbdAdapter, CfbdError

if TYPE_CHECKING:
    import pandas as pd

app = typer.Typer(help="Bowl Mania win probabilities and confidence picks.", no_args_is_help=True)

SeasonOption = Annotated[int, typer.Option("--season", help="The season year, such as 2026.")]


def _not_ready(command: str, season: int) -> None:
    typer.echo(f"{command} for season {season} is not implemented yet.", err=True)
    raise typer.Exit(code=1)


RefreshOption = Annotated[
    bool,
    typer.Option(
        "--refresh",
        help="Call the API again for each raw file, also when the file exists. "
        "Use it for the current season.",
    ),
]


ToOption = Annotated[
    int | None,
    typer.Option(
        "--to",
        help="The last season of a range, such as 2026. One run with one call budget "
        "covers all the seasons from --season to --to.",
    ),
]

DownloadOnlyOption = Annotated[
    bool,
    typer.Option(
        "--download-only",
        help="Download the raw files for each season and stop. Do not convert, validate "
        "or write tables. A file that exists makes no call unless you also give --refresh.",
    ),
]

_MAX_FAILURES_SHOWN = 5


def _schema_message(season: int, error: pandera.errors.SchemaErrors) -> str:
    failures = cast("pd.DataFrame", error.failure_cases)  # pyright: ignore[reportUnknownMemberType] -- pandera gives no type for failure_cases.
    lines = [
        f"- column {row['column']!r}, check {row['check']!r}, row {row['index']!r}"
        for row in failures.head(_MAX_FAILURES_SHOWN).to_dict("records")
    ]
    header = (
        f"Season {season}: a table breaks its schema. {len(failures)} failures. The first ones:"
    )
    return "\n".join([header, *lines])


def _download(adapter: CfbdAdapter, years: range) -> None:
    """Fetch the raw files for each season, then print the season count and the call count."""
    for year in years:
        try:
            adapter.fetch(year)
        except CfbdError as error:
            typer.echo(f"Season {year}: {error}", err=True)
            typer.echo(f"API calls used: {adapter.calls}, /info included.", err=True)
            raise typer.Exit(code=1) from error
    typer.echo(
        f"Seasons downloaded: {len(years)}. API calls used: {adapter.calls}, /info included."
    )


@app.command()
def ingest(
    season: SeasonOption,
    refresh: RefreshOption = False,
    to: ToOption = None,
    download_only: DownloadOnlyOption = False,
) -> None:
    """Fetch each source and write canonical tables, for one season or a range."""
    last = season if to is None else to
    if last < season:
        typer.echo(f"--to {last} is before --season {season}.", err=True)
        raise typer.Exit(code=1)
    adapter = CfbdAdapter(refresh=refresh)
    years = range(season, last + 1)
    if download_only:
        _download(adapter, years)
        return
    for year in years:
        try:
            keys = adapter.ingest(year)
        except CfbdError as error:
            typer.echo(f"Season {year}: {error}", err=True)
            raise typer.Exit(code=1) from error
        except pandera.errors.SchemaErrors as error:
            typer.echo(_schema_message(year, error), err=True)
            raise typer.Exit(code=1) from error
        for key in keys:
            typer.echo(key)


@app.command()
def predict(season: SeasonOption) -> None:
    """Write win probabilities for each bowl game."""
    _not_ready("predict", season)


@app.command()
def optimize(season: SeasonOption) -> None:
    """Assign confidence points to the picks."""
    _not_ready("optimize", season)


@app.command()
def backtest(season: SeasonOption) -> None:
    """Score models and optimizers on a past season."""
    _not_ready("backtest", season)


if __name__ == "__main__":
    app()
