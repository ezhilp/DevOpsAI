from __future__ import annotations

import logging
import sys

from app.config import LOG_LEVEL


LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"


def get_log_level(level_name: str | None = None) -> int:
    configured_level = level_name or LOG_LEVEL
    level = logging.getLevelName(configured_level.upper())
    return level if isinstance(level, int) else logging.INFO


def configure_logging(level_name: str | None = None) -> None:
    level = get_log_level(level_name)
    logging.basicConfig(level=level, format=LOG_FORMAT, stream=sys.stdout)
    logging.getLogger().setLevel(level)
