# Project setup

On 2026-12-11, the owner made these choices in a Claude Code session:

- Stack: Python, managed with uv.
- Objectives: build both optimizers. First, maximum expected points. Second, maximum chance to win a pool, with opponents simulated from ESPN pick shares.
- Scope: build the full project (data pipeline, backtests, model research) before the first picks. The owner accepted that 2026 picks may wait on this work.
- Layout: the owner accepted the proposed layout without changes. It has `src/bowlmania/` with `sources/`, `features/`, `models/`, `optimize/` and `evaluate/`, one folder per year under `seasons/`, and `docs/research/` and `docs/decisions/`.
- Pipeline: a plain CLI with parquet files. No DVC or Airflow.
- Experiment tracking: a results CSV in `docs/research/`, not MLflow.
- Raw data stays out of git. See [data storage](data-storage.md).
- Data source research comes after the layout is in place. The owner did not want a CollegeFootballData.com key chosen before that research.

The repo is not versioned. On 2026-12-11 it was an experiment, so release-please does not apply (see the owner's release rules in `repos/home/docs/release-rules.md`).

Related: [guardrails](guardrails.md), [open questions](open-questions.md).
