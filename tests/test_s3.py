"""Run the storage round-trip against a moto S3 server with s3fs."""

import uuid
from collections.abc import Iterator

import pandas as pd
import pytest
from moto.server import ThreadedMotoServer
from upath import UPath

from bowlmania import storage, tables


@pytest.fixture(scope="module")
def s3_endpoint() -> Iterator[str]:
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
    server.start()
    host, port = server.get_host_and_port()
    yield f"http://{host}:{port}"
    server.stop()


@pytest.fixture
def s3_bucket(s3_endpoint: str, monkeypatch: pytest.MonkeyPatch) -> UPath:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ENDPOINT_URL", s3_endpoint)
    name = f"bowlmania-test-{uuid.uuid4().hex[:12]}"
    bucket = UPath(f"s3://{name}")
    bucket.mkdir()
    monkeypatch.setenv(storage.DATA_ROOT_ENV, f"s3://{name}/prefix")
    return bucket


def test_s3_bytes_round_trip(s3_bucket: UPath) -> None:
    storage.write_file("raw/espn/2026/bowls.json", b"x")
    assert storage.read_file("raw/espn/2026/bowls.json") == b"x"
    assert (s3_bucket / "prefix" / "raw" / "espn" / "2026" / "bowls.json").read_bytes() == b"x"


def test_s3_table_round_trip(s3_bucket: UPath) -> None:
    table = pd.DataFrame({"game_id": ["g1"], "home_points": [7], "away_points": [3]})
    tables.write_table("results", table, 2026, "espn")
    assert (s3_bucket / "prefix" / "interim" / "2026" / "results__espn.parquet").exists()
    pd.testing.assert_frame_equal(tables.read_table("results", 2026, "espn"), table)
