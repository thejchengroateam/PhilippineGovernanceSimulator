"""Logging configuration shared by source runs and packaged builds."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from .paths import AppPaths

LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
MAX_LOG_BYTES = 1_000_000
LOG_BACKUP_COUNT = 3


def configure_logging(paths: AppPaths, level: int = logging.INFO) -> None:
    """Configure file logging and, when available, console logging.

    Windowed PyInstaller executables have no console streams, so the file
    handler in the user's data directory is the primary diagnostics channel.
    """

    handlers: list[logging.Handler] = []

    try:
        paths.log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(
            RotatingFileHandler(
                paths.log_file,
                maxBytes=MAX_LOG_BYTES,
                backupCount=LOG_BACKUP_COUNT,
                encoding="utf-8",
            )
        )
    except OSError:
        # A read-only or unavailable data directory must not prevent startup.
        pass

    if sys.stderr is not None:
        handlers.append(logging.StreamHandler(sys.stderr))

    if not handlers:
        handlers.append(logging.NullHandler())

    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=handlers,
        force=True,
    )
