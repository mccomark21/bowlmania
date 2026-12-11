# Review lessons

## 2026-12-11: first scaffold review

On 2026-12-11, an independent review agent checked PR #2 before the merge. CI passed, but the review found 3 blockers and 7 smaller issues. The scaffold agent fixed all 10 before the merge (`mccomark21/bowlmania@ad01b3c`).

The blockers:

1. pandera coercion changed bad values silently (24.7 became 24, "False" became True).
2. The tables had no compound-key uniqueness and no check that pick shares sum to 1.
3. The rule "a suppression needs a reason" was written down but nothing enforced it.

Lesson: a green CI run did not prove that the guardrails worked. The reviewer found the gaps by writing bad data and bad code on purpose, then checking that something failed. Brief later reviewers to probe in this way.

Process from 2026-12-11: each feature PR gets an independent review agent before the merge. The reviewer gets the spec pointers, not the builder's conclusions.

Related: [guardrails](guardrails.md).

## 2026-12-11: four rounds on the storage PR

PR #4 (`mccomark21/bowlmania@7ab9594`) needed four review rounds. Each round found another way past the rule "only storage may touch data files":

1. Round 1: the check matched method names, and a rename got past it. The helpers took any path.
2. Round 2: `DataFrame.to_*` with a path, `pd.io`, `importlib`, and parquet I/O in native code got past the runtime hook.
3. Round 3: the AST test skipped `scripts/`. `joblib.dump` and `plt.savefig` got past.
4. Round 4: a narrow check of the round-3 fixes only. Clean.

Lessons:

- A deny-list of I/O functions cannot be complete. Ban whole modules, and block the capability (no path objects outside storage) instead of spellings.
- Make each check read its scope from one source of truth. The AST test reads its file list from ruff.
- Set the blocker bar before the review. On 2026-12-11 the bar became: a hole that ordinary, non-malicious code hits by accident, or a check that does not run in CI. Contrived evasion is a nit. Without a bar, each round finds a more exotic hole and the review does not end.
- After a round of fixes, run a narrow review of those fixes, not a new open search.

## 2026-12-11: CFBD source and the live backfill

PR #12 (`mccomark21/bowlmania@bbeea88`) needed two review rounds.

1. Round 1 found a blocker. The floor check skipped the first call of each CLI run. The 200-call cap never applied, because each run made a new client. The fix calls `/info` before the first data call. It also adds `ingest --season A --to B`, which uses one client for all seasons.
2. Round 2: a narrow check of the round-1 fixes only. Clean.

The live backfill then found two failure modes: the HTTP 429 burst limit and a read timeout. See [CFBD API](cfbd-api.md#backfill-run-2026-12-11). PR #16 (`mccomark21/bowlmania@b1b9580`) added call spacing and a stop on 429.

Lessons:

- Probe reviews found real holes in the call budget that CI could not find.
- No test with fake transports could show the 429 limit or the read timeout. Only live runs showed them.
- Plan a small live smoke run before a big live run.
