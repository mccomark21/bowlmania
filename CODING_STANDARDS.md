# Coding standards

A reviewer can check each rule below. A PR that breaks a rule does not merge.

## Data

1. An adapter writes only canonical tables. It writes raw files only under
   `storage.raw_dir(<source>, <season>)`.
2. Each canonical table has a pandera model in `src/bowlmania/schema.py`.
3. Code validates each canonical table with `schema.validate` before it writes the table.
4. A schema change has a test that shows a bad table fails validation.
5. Code gets every data path from `bowlmania.storage`. No module builds a data path by hand.
6. No data file is in git. Only `data/README.md` is tracked under `data/`.

## Models and optimizers

1. Every win-probability model follows the `WinProbabilityModel` Protocol in
   `src/bowlmania/models/base.py`.
2. A model returns home win probabilities from 0 to 1, indexed by `game_id`.
3. Code that uses random numbers takes a seed as an argument.
4. Each backtest run adds one row to `docs/research/results.csv`.

## Notebooks

1. A notebook is for exploration only.
2. A notebook holds no logic that `src/` needs. Move that logic to `src/` and add a test.
3. A notebook name starts with a two-digit number, such as `01-spread-calibration.ipynb`.

## Secrets

1. No secret is in git. Put secrets in `.env`, which git ignores.
2. `.env.example` holds key names only, with no values.
3. No credential is in code, in a notebook, or in a config file.

## Code

1. `uv run ruff check`, `uv run ruff format --check`, `uv run pyright`, and
   `uv run pytest` pass.
2. Pyright runs in strict mode.
3. Each public module, class, and function has a docstring.
4. A new `noqa` or `type: ignore` comment states the reason on the same line.

## Decisions

1. A choice that is hard to reverse gets a short decision record in `docs/decisions/`.
