"""Central logging configuration for Sofiyan Music."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler

import config

os.makedirs(config.LOGS_DIR, exist_ok=True)
LOG_FILE = os.path.join(config.LOGS_DIR, "sofiyan_music.log")

_formatter = logging.Formatter(
    "[%(asctime)s] [%(levelname)s] [%(name)s] - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
)

_file_handler = RotatingFileHandler(LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8")
_file_handler.setFormatter(_formatter)

_stream_handler = logging.StreamHandler(sys.stdout)
_stream_handler.setFormatter(_formatter)

logging.basicConfig(level=logging.INFO, handlers=[_file_handler, _stream_handler])

# Quiet down noisy third-party loggers
for noisy in ("pyrogram", "pymongo", "aiohttp", "apscheduler"):
    logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


LOGGER = get_logger("SofiyanMusic")
