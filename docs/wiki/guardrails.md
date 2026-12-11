# Guardrails

On 2026-12-11, the owner approved all four proposed guardrails, to be in place before feature work:

1. ruff and pyright in strict mode, run by pre-commit.
2. pandera validation on every canonical table. The aim: a source adapter cannot write bad data.
3. CI on GitHub Actions for lint, types and tests on every PR.
4. `CLAUDE.md` and `CODING_STANDARDS.md` for agents and reviewers.

On 2026-12-11, PR #2 (`chore: scaffold the project layout and guardrails`) merged as `mccomark21/bowlmania@ad01b3c`.

As of `mccomark21/bowlmania@ad01b3c`:

- `schema.py` holds pandera models with coercion off, compound-key uniqueness, a check that pick shares sum to 1, and UTC kickoff times.
- `tables.py` holds validated read and write helpers. `sources/base.py` validates every declared table, and an adapter cannot skip that step.
- A suppression (`noqa`, `type: ignore`, `pyright: ignore`) needs a ` -- reason`. `tests/test_suppressions.py` enforces this, because ruff and pyright cannot.
- `season.py` holds a pydantic schema for `seasons/<year>/season.toml`.
- CI runs `uv sync --locked`, ruff, pyright, pytest and `pre-commit run --all-files`.

See [review lessons](review-lessons.md) for what the first review found.

Related: [project setup](project-setup.md).
