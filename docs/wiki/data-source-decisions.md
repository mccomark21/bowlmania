# Data source decisions

Source: the data source survey of 2026-12-11 on branch `docs/data-source-research` (PR #6), file `docs/research/2026-12-11-data-sources.md`.

On 2026-12-11, the owner decided:

- Backtests: the main backtests start in 2013, the first year with CFBD betting lines. Models that use only ratings also get a longer backtest from 2000.
- Opt-outs: enter key opt-outs by hand for the current season only. No backtest of this signal, because no history exists.
- Pick shares: the owner said "lets use playwright to quickly scrape them". On 2026-12-11 the survey found that Disney's terms bar automated access, scraping and redistribution. Rule from this decision: keep scraped pick shares local or in the private data store. Never commit them to the public repo.
- CFBD key: open. The owner asked on 2026-12-11 whether other valid sources exist. See [open questions](open-questions.md).

Related: [data storage](data-storage.md), [ESPN Bowl Mania rules](espn-bowl-mania-rules.md), [project setup](project-setup.md).
