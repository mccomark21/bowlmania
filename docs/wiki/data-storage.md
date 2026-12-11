# Data storage

- On 2026-12-11, the owner said: "I'd like to store data on AWS S3." The owner offered to help set up the connection and to choose the bucket location and structure.
- On 2026-12-11, the machine had AWS CLI 2.37.0 and one profile, `portfolio`. No bowlmania profile or bucket existed yet.
- On 2026-12-11, the scaffold brief asked for a storage module with a data root set by `BOWLMANIA_DATA_ROOT` (default: local `data/`). The brief excluded S3 code until the setup is done.

Open: bucket name, region, prefix layout, IAM scope, and the profile that agents use. See [open questions](open-questions.md).

## 2026-12-11: S3 setup postponed

- On 2026-12-11, the owner said: "lets skip past the S3 setup but lets set ourselves up so we can migrate data into s3 easily in the future".
- Plan, proposed the same day: all reads and writes go through `bowlmania.storage`. The data root is a URL (`data/` today, `s3://...` later), and a lint rule bans direct file I/O outside that module. The local folder tree uses the same keys as the future S3 prefixes. Then the move to S3 is one `aws s3 sync` plus a change to `BOWLMANIA_DATA_ROOT`.
- This work waited for the scaffold PR (#2). PR #2 merged on 2026-12-11, and a subagent started the work on branch `feat/storage-portable` the same day.
