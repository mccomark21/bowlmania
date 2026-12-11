# bowlmania wiki

This wiki is a dated record of decisions, findings and lessons. It does not describe the code as it is today. Each claim carries a date or a commit. Read this index before a decision.

## Decisions

- [Project setup](project-setup.md): stack, layout, objectives and scope that the owner chose on 2026-12-11.
- [Guardrails](guardrails.md): lint, types, schema checks, CI and agent rules that the owner chose on 2026-12-11.
- [Data source decisions](data-source-decisions.md): backtest years, opt-outs and pick shares, decided on 2026-12-11.
- [Data storage](data-storage.md): S3 chosen, then postponed on 2026-12-11. Storage made ready for S3 in PR #4 (`7ab9594`).

## Sources

- [CFBD API](cfbd-api.md): tier, call budget, endpoints and data gaps, found in a probe on 2026-12-11. Backfill run, rate limits and raw data gaps added on 2026-12-11.

## Domain

- [ESPN Bowl Mania rules](espn-bowl-mania-rules.md): what we know about scoring, locks and playoff games, and what is not confirmed.

## Environment

- [Dev environment](dev-environment.md): Windows Application Control blocks and the API key scope, found on 2026-12-11.

## People and process

- [Owner preferences](owner-preferences.md): how the owner wants work done.
- [Review lessons](review-lessons.md): what reviews found, how to brief reviewers, and the blocker bar.
- [Open questions](open-questions.md): questions that block or shape later work.
