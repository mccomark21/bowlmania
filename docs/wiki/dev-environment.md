# Dev environment

Facts about the owner's Windows machine. Each claim carries the date it was found.

## Windows Application Control (2026-12-11)

- On 2026-12-11, Windows Application Control blocked `.venv\Scripts\bowlmania.exe` and `pyright.exe` at some times. At other times it did not block them.
- The cause is not known.
- `uv run python -m bowlmania.cli` and `uv run python -m pyright` worked.
- PR #17 (`mccomark21/bowlmania@7abb7fa`) changed the pyright check to `uv run python -m pyright`.

## CFBD API key (2026-12-11)

- The key `CFBD_API_KEY` is a Windows user environment variable.
- A shell that started before the key was set does not see it. That shell must read the key from the user scope.

Related: [CFBD API](cfbd-api.md).
