# Data storage

- On 2026-12-11, the owner said: "I'd like to store data on AWS S3." The owner offered to help set up the connection and to choose the bucket location and structure.
- On 2026-12-11, the machine had AWS CLI 2.37.0 and one profile, `portfolio`. No bowlmania profile or bucket existed yet.
- On 2026-12-11, the scaffold brief asked for a storage module with a data root set by `BOWLMANIA_DATA_ROOT` (default: local `data/`). The brief excluded S3 code until the setup is done.

Open: bucket name, region, prefix layout, IAM scope, and the profile that agents use. See [open questions](open-questions.md).
