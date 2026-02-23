"""Cleaner entrypoint — purge expired data from S3 and Postgres."""

import logging
import sys

from config import Config
from container.cleaner import CleanerContainer

logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
    stream=sys.stdout,
)

if __name__ == "__main__":
    config = Config.from_env()
    container = CleanerContainer(config)
    container.run()
