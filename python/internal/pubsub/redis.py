"""Redis pub/sub publisher and subscriber."""

from __future__ import annotations

import json

import redis as redis_lib


class RedisPublisher:
    def __init__(self, url: str):
        self.client = redis_lib.from_url(url)

    def publish(self, channel: str, message: dict) -> None:
        """Publish JSON-serialized message to channel."""
        self.client.publish(channel, json.dumps(message))


class RedisSubscriber:
    def __init__(self, url: str):
        self.client = redis_lib.from_url(url)

    def subscribe(self, channel: str, callback) -> None:
        """Subscribe to channel, call callback(message: dict) for each message. Blocks."""
        pubsub = self.client.pubsub()
        pubsub.subscribe(channel)
        for raw in pubsub.listen():
            if raw["type"] == "message":
                msg = json.loads(raw["data"])
                callback(msg)
