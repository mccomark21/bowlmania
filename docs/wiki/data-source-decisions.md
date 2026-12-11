# Data source decisions

Source: the data source survey of 2026-12-11 on branch `docs/data-source-research` , file `docs/research/2026-12-11-data-sources.md`.

On 2026-12-11, the owner decided:

- Backtests: the main backtests start in 2013, the first year with CFBD betting lines. Models that use only ratings also get a longer backtest from 2000.
- Opt-outs: enter key opt-outs by hand for the current season only. No backtest of this signal, because no history exists.
- Pick shares: the owner chose a source on 2026-12-11. The owner asked that this repo not name it. Pick-share data stays out of git.
- CFBD: on 2026-12-11 the owner gave a free key. It is stored in the Windows user environment variable `CFBD_API_KEY`, not in git.

Related: [data storage](data-storage.md), [ESPN Bowl Mania rules](espn-bowl-mania-rules.md), [project setup](project-setup.md).
