# bowlmania

An applied data science project for ESPN Bowl Mania confidence picks. It runs once a year.

## Purpose

The project builds a win probability for each college football bowl game.
It then assigns ESPN Bowl Mania confidence points with one of two optimizers:

- **Expected points.** Maximize the expected confidence points of one entry.
- **Pool win.** Maximize the chance to win a pool. The optimizer simulates
  opponents from ESPN pick shares with Monte Carlo draws.

The data sources are not chosen yet. A research step comes next. Until then,
the code holds interfaces and stubs only.

## Setup

1. Install [uv](https://docs.astral.sh/uv/).
2. Run `uv sync`.
3. Run `uv run pre-commit install`.
4. Copy `.env.example` to `.env` and set the values.

The data root is `data/` by default. Set `BOWLMANIA_DATA_ROOT` to use another path.

## Checks

```sh
uv run ruff check
uv run ruff format --check
uv run pyright
uv run pytest
```

CI runs the same four checks on each pull request and each push to `main`.

## Annual runbook (outline)

This outline is a draft. Each step is a stub until the data research step is done.

1. Copy `seasons/<last year>/season.toml` to `seasons/<year>/season.toml`.
2. After ESPN posts the bowl list, fill in the games, the pool size, and the scoring rules.
3. Run `uv run bowlmania ingest --season <year>`.
4. Run `uv run bowlmania backtest --season <last year>` and add the rows to `docs/research/results.csv`.
5. Run `uv run bowlmania predict --season <year>`.
6. Run `uv run bowlmania optimize --season <year>`.
7. Enter the picks in ESPN before the lock time.
8. After the last game, ingest the results and record the score.

## Layout

| Path | Contents |
| --- | --- |
| `src/bowlmania/cli.py` | The command-line interface. |
| `src/bowlmania/schema.py` | Pandera models for the canonical tables (draft). |
| `src/bowlmania/storage.py` | Data root and path helpers. |
| `src/bowlmania/sources/` | Source adapters. |
| `src/bowlmania/features/` | Feature builders. |
| `src/bowlmania/models/` | Win-probability models. |
| `src/bowlmania/optimize/` | Confidence-point optimizers. |
| `src/bowlmania/evaluate/` | Metrics and the backtest harness. |
| `seasons/<year>/` | The settings for one season. |
| `notebooks/` | Exploration only. |
| `docs/research/` | Research notes and backtest results. |
| `docs/decisions/` | Short decision records. |
