# Data storage

- On 2026-12-11, the owner said: "I'd like to store data on AWS S3." The owner offered to help set up the connection and to choose the bucket location and structure.
- On 2026-12-11, the machine had AWS CLI 2.37.0 and one profile, `portfolio`. No bowlmania profile or bucket existed yet.
- On 2026-12-11, the scaffold brief asked for a storage module with a data root set by `BOWLMANIA_DATA_ROOT` (default: local `data/`). The brief excluded S3 code until the setup is done.

Open: bucket name, region, prefix layout, IAM scope, and the profile that agents use. See [open questions](open-questions.md).

## 2026-12-11: S3 setup postponed

- On 2026-12-11, the owner said: "lets skip past the S3 setup but lets set ourselves up so we can migrate data into s3 easily in the future".
- Plan, proposed the same day: all reads and writes go through `bowlmania.storage`. The data root is a URL (`data/` today, `s3://...` later), and a lint rule bans direct file I/O outside that module. The local folder tree uses the same keys as the future S3 prefixes. Then the move to S3 is one `aws s3 sync` plus a change to `BOWLMANIA_DATA_ROOT`.
- This work waited for the scaffold PR (#2). PR #2 merged on 2026-12-11, and a subagent started the work on branch `feat/storage-portable` the same day.

## 2026-12-11: storage made ready for S3

On 2026-12-11, PR #4 merged as `mccomark21/bowlmania@7ab9594`, after four review rounds. As of that commit:

- `BOWLMANIA_DATA_ROOT` is a URL read through `universal-pathlib`. The default is local `data/`. `s3fs` is in the optional extra `s3`.
- `storage.write_file(key, data)` and `storage.read_file(key)` take a key relative to the data root and reject `..`, absolute keys, protocols, and key parts that end in `.` or a space.
- Only `storage.py` and `tables.py` may touch data files. Ruff TID251 bans the I/O modules elsewhere. An AST test (`tests/test_data_io.py`) reads its file list from `ruff check --show-files` and flags `.to_<fmt>(path)`, `savefig(path)`, `__import__` and dynamic `getattr`. Pytest patches pandas I/O and adds an audit hook at runtime. A pre-commit hook rejects notebook shell and file magics.
- A moto test runs the storage round-trip against a fake S3 bucket in CI.
- `storage.read_season_config(year)` finds `seasons/` from the package location. It assumes an editable install from the repo.

To move to S3: `uv sync --extra s3`, `aws s3 sync data/ s3://<bucket>/<prefix>/`, then set `BOWLMANIA_DATA_ROOT`. The README holds the same steps.
