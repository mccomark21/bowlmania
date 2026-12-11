# Agent instructions

Read these files before you change the repo:

1. `docs/wiki/index.md`: the project wiki. It may not exist yet.
2. `CODING_STANDARDS.md`: the rules that a reviewer checks.

All prose follows the owner's Simplified Technical English rules.
This includes comments, docstrings, error messages, commit messages, and PR text.

## No workarounds

If a convention is broken, fix it before you start feature work.
Do not work around a broken convention. Do not skip a test to make a check pass.
Fix the cause. If you cannot fix the cause, stop and tell the owner.

A lint or type suppression is allowed only when it names the rule and states a
reason on the same line, for example `# noqa: RUF012 -- pandera reads a list here.`
Use `# pyright: ignore[rule]`. Pyright ignores `# type: ignore`.
A test fails on a suppression with no reason.

## Checks

Run these checks before you commit. All of them must pass.

```sh
uv run ruff check
uv run ruff format --check
uv run python -m pyright
uv run pytest
uv run pre-commit run --all-files
```

## Rules for this repo

- The repo is not versioned. Do not add release-please.
- Write each PR title as a Conventional Commit.
- Do not edit `docs/wiki/` unless the task is about the wiki.
