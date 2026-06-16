import logging

from app.logging_config import configure_logging


APP_LOGGER_NAME = "k8s-action"


def get_logger(name: str | None = None) -> logging.Logger:
    configure_logging()
    return logging.getLogger(name or APP_LOGGER_NAME)
