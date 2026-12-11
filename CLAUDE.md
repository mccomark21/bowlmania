# Agent instructions

Read these files before you change the repo:

1. `docs/wiki/index.md`: the project wiki. It may not exist yet.
2. `CODING_STANDARDS.md`: the rules that a reviewer checks.
3. `C:/Users/mccom/repos/home/docs/writing-style.md`: the rules for all English text.

## No workarounds

If a convention is broken, fix it before you start feature work.
Do not work around a broken convention. Do not add a `noqa`, a `type: ignore`,
or a skipped test to make a check pass. Fix the cause. If you cannot fix the cause,
stop and tell the owner.

## Checks

Run these four checks before you commit. All four must pass.

```sh
uv run ruff check
uv run ruff format --check
uv run pyright
uv run pytest
```

## Rules for this repo

- The repo is not versioned. Do not add release-please.
- Write each PR title as a Conventional Commit.
- Do not edit `docs/wiki/` unless the task is about the wiki.
