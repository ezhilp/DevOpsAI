import logging
import os
import sys


LOG_LEVEL_ENV = "LOG_LEVEL"
DEFAULT_LOG_LEVEL = "DEBUG"
LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
APP_LOGGER_NAME = "k8s-reasoning-agent"


def get_log_level(level_name: str | None = None) -> int:
    configured_level = level_name or os.getenv(LOG_LEVEL_ENV, DEFAULT_LOG_LEVEL)
    level = logging.getLevelName(configured_level.upper())

    if isinstance(level, int):
        return level

    return logging.INFO


def configure_logging(level_name: str | None = None) -> None:
    level = get_log_level(level_name)

    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        stream=sys.stdout,
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    for handler in root_logger.handlers:
        handler.setLevel(level)


def get_logger(name: str | None = None) -> logging.Logger:
    configure_logging()
    return logging.getLogger(name or APP_LOGGER_NAME)
