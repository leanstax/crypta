"""Tests for Redis pub/sub fakes."""

from __future__ import annotations

from tests.fakes.redis import FakeRedisPublisher, FakeRedisSubscriber


class TestFakeRedisPublisher:
    def test_captures_messages(self):
        pub = FakeRedisPublisher()
        pub.publish("candle.collected", {"symbol": "BTCUSDT", "interval": "1h", "key": "raw/BTCUSDT/1h/1000.json"})
        pub.publish("candle.collected", {"symbol": "ETHUSDT", "interval": "4h", "key": "raw/ETHUSDT/4h/2000.json"})

        assert len(pub.published) == 2
        assert pub.published[0] == ("candle.collected", {"symbol": "BTCUSDT", "interval": "1h", "key": "raw/BTCUSDT/1h/1000.json"})
        assert pub.published[1][0] == "candle.collected"

    def test_starts_empty(self):
        pub = FakeRedisPublisher()
        assert pub.published == []


class TestFakeRedisSubscriber:
    def test_delivers_messages_to_callback(self):
        messages = [
            {"symbol": "BTCUSDT", "interval": "1h", "key": "raw/BTCUSDT/1h/1000.json"},
            {"symbol": "ETHUSDT", "interval": "4h", "key": "raw/ETHUSDT/4h/2000.json"},
        ]
        sub = FakeRedisSubscriber(messages)
        received = []
        sub.subscribe("candle.collected", lambda msg: received.append(msg))

        assert received == messages

    def test_empty_messages(self):
        sub = FakeRedisSubscriber([])
        received = []
        sub.subscribe("candle.collected", lambda msg: received.append(msg))
        assert received == []
