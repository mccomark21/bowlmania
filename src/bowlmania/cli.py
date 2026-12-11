"""Command-line interface. ``ingest`` works. The other commands are stubs."""

from __future__ import annotations

from typing import Annotated

import typer

from bowlmania.sources.cfbd import CfbdAdapter, CfbdError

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


@app.command()
def ingest(season: SeasonOption, refresh: RefreshOption = False) -> None:
    """Fetch each source and write canonical tables."""
    adapter = CfbdAdapter(refresh=refresh)
    try:
        keys = adapter.ingest(season)
    except CfbdError as error:
        typer.echo(str(error), err=True)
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
