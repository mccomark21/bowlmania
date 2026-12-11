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
