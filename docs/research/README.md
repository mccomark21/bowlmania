# research

This directory holds research notes and backtest results.

- Write one Markdown file for each research question.
- Each backtest run adds one row to `results.csv`.

## results.csv columns

| Column | Meaning |
| --- | --- |
| `run_date` | The date of the run, in ISO 8601. |
| `season` | The season that the run scores. |
| `model` | The model name. |
| `optimizer` | `expected_points` or `pool_win`. |
| `brier` | The Brier score of the win probabilities. |
| `log_loss` | The log loss of the win probabilities. |
| `points` | The confidence points that the pick sheet earned. |
| `pool_rank` | The rank in the pool, if known. |
| `notes` | Free text. |
