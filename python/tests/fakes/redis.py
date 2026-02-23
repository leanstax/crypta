"""Fake Redis pub/sub for testing."""

from __future__ import annotations


class FakeRedisPublisher:
    def __init__(self):
        self.published: list[tuple[str, dict]] = []

    def publish(self, channel: str, message: dict) -> None:
        self.published.append((channel, message))


class FakeRedisSubscriber:
    def __init__(self, messages: list[dict]):
        """Pre-load messages to deliver when subscribe is called."""
        self.messages = messages

    def subscribe(self, channel: str, callback) -> None:
        for msg in self.messages:
            callback(msg)
