<p align="center"><img src="docs/assets/bowlmania-band.gif" alt="An ASCII marching band marches onto a football field and forms the word BOWLMANIA."></p>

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

The data root is `data/` by default. Set `BOWLMANIA_DATA_ROOT` to use another path or URL.

## Move data to S3

The code reads and writes data only through `bowlmania.storage` and `bowlmania.tables`.
The keys under the data root are the same as the S3 keys. To move the data:

1. Run `uv sync --extra s3` to install `s3fs`.
2. Run `aws s3 sync data/ s3://<bucket>/<prefix>/`.
3. Set the environment variable `BOWLMANIA_DATA_ROOT` to `s3://<bucket>/<prefix>`.

The code needs no change. `s3fs` reads AWS credentials from the standard AWS credential chain,
such as `AWS_PROFILE`.

## Checks

```sh
uv run ruff check
uv run ruff format --check
uv run python -m pyright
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

If Windows Application Control blocks `bowlmania.exe` in `.venv`, run the module instead.
For example, use `uv run python -m bowlmania.cli ingest --season <year>`.
The checks run Pyright as `python -m pyright` for the same reason.

## Layout

| Path | Contents |
| --- | --- |
| `src/bowlmania/cli.py` | The command-line interface. |
| `src/bowlmania/schema.py` | Pandera models for the canonical tables (draft). |
| `src/bowlmania/storage.py` | Data root, path helpers, and file I/O. |
| `src/bowlmania/tables.py` | Read and write canonical tables. |
| `src/bowlmania/sources/` | Source adapters. |
| `src/bowlmania/features/` | Feature builders. |
| `src/bowlmania/models/` | Win-probability models. |
| `src/bowlmania/optimize/` | Confidence-point optimizers. |
| `src/bowlmania/evaluate/` | Metrics and the backtest harness. |
| `seasons/<year>/` | The settings for one season. |
| `notebooks/` | Exploration only. |
| `docs/research/` | Research notes and backtest results. |
| `docs/decisions/` | Short decision records. |
