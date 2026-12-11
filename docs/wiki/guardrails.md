# Guardrails

On 2026-12-11, the owner approved all four proposed guardrails, to be in place before feature work:

1. ruff and pyright in strict mode, run by pre-commit.
2. pandera validation on every canonical table. The aim: a source adapter cannot write bad data.
3. CI on GitHub Actions for lint, types and tests on every PR.
4. `CLAUDE.md` and `CODING_STANDARDS.md` for agents and reviewers.

On 2026-12-11, a subagent started the scaffold PR (`chore: scaffold the project layout and guardrails`). Record its PR number and merge commit here when it merges.

Related: [project setup](project-setup.md).
