"""Fake S3 client for testing — stores objects in-memory."""

from __future__ import annotations

import time


class FakeS3Client:
    def __init__(self):
        self.store: dict[str, str] = {}

    def put(self, data: str, symbol: str, interval: str) -> str:
        key = f"raw/{symbol}/{interval}/{int(time.time() * 1000)}.json"
        self.store[key] = data
        return key

    def get(self, key: str) -> str:
        return self.store[key]

    def delete(self, key: str) -> None:
        self.store.pop(key, None)

    def list_keys(self, prefix: str) -> list[str]:
        return [k for k in self.store if k.startswith(prefix)]
