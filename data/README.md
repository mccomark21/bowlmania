# data

Git ignores every file in this directory except this README.

The data does not go in git because it is large and it changes each season.
Some source terms may also not allow redistribution.

The code finds the data root with `bowlmania.storage.data_root()`.
Set `BOWLMANIA_DATA_ROOT` to use a path other than `data/`.
The data will move to AWS S3 later. The S3 setup is not done.

Layout:

- `raw/<source>/<season>/`: files as each source delivers them.
- `interim/<season>/`: validated canonical tables.
- `processed/<season>/`: features, predictions, and picks.
