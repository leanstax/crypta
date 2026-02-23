"""Analyzer entrypoint — subscribe to Redis, compute indicators, write to Postgres."""

import logging
import sys

from config import Config
from container.analyzer import AnalyzerContainer

logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
    stream=sys.stdout,
)

if __name__ == "__main__":
    config = Config.from_env()
    container = AnalyzerContainer(config)
    container.run()
