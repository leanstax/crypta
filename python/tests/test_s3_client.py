"""Tests for S3 client using FakeS3Client."""

from __future__ import annotations

import json

from tests.fakes.s3 import FakeS3Client


class TestFakeS3Client:
    def test_put_get_roundtrip(self):
        s3 = FakeS3Client()
        data = json.dumps([{"timestamp": 1, "open": 100}])
        key = s3.put(data, "BTCUSDT", "1h")

        assert key.startswith("raw/BTCUSDT/1h/")
        assert key.endswith(".json")
        assert s3.get(key) == data

    def test_list_keys_with_prefix(self):
        s3 = FakeS3Client()
        s3.store["raw/BTCUSDT/1h/1000.json"] = "{}"
        s3.store["raw/BTCUSDT/4h/2000.json"] = "{}"
        s3.store["raw/ETHUSDT/1h/3000.json"] = "{}"

        btc_1h = s3.list_keys("raw/BTCUSDT/1h/")
        assert btc_1h == ["raw/BTCUSDT/1h/1000.json"]

        btc_all = s3.list_keys("raw/BTCUSDT/")
        assert len(btc_all) == 2

        all_keys = s3.list_keys("raw/")
        assert len(all_keys) == 3

    def test_delete(self):
        s3 = FakeS3Client()
        s3.store["raw/BTCUSDT/1h/1000.json"] = "{}"

        s3.delete("raw/BTCUSDT/1h/1000.json")
        assert s3.list_keys("raw/") == []

    def test_delete_nonexistent_is_noop(self):
        s3 = FakeS3Client()
        s3.delete("raw/nonexistent/key.json")  # should not raise
