"""Collector entrypoint — fetch klines, dump to S3, publish events."""

import logging
import sys

from config import Config
from container.collector import CollectorContainer

logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
    stream=sys.stdout,
)

if __name__ == "__main__":
    config = Config.from_env()
    container = CollectorContainer(config)
    container.run()
