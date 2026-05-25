import logging

from app import logger


def test_get_log_level_defaults_to_info(monkeypatch):
    monkeypatch.delenv(logger.LOG_LEVEL_ENV, raising=False)

    assert logger.get_log_level() == logging.INFO


def test_get_log_level_reads_env_value(monkeypatch):
    monkeypatch.setenv(logger.LOG_LEVEL_ENV, "DEBUG")

    assert logger.get_log_level() == logging.DEBUG


def test_get_log_level_accepts_lowercase_env_value(monkeypatch):
    monkeypatch.setenv(logger.LOG_LEVEL_ENV, "warning")

    assert logger.get_log_level() == logging.WARNING


def test_get_log_level_falls_back_to_info_for_invalid_value(monkeypatch):
    monkeypatch.setenv(logger.LOG_LEVEL_ENV, "chatty")

    assert logger.get_log_level() == logging.INFO


def test_get_logger_returns_named_logger(monkeypatch):
    monkeypatch.setenv(logger.LOG_LEVEL_ENV, "ERROR")

    log = logger.get_logger("app.test")

    assert log.name == "app.test"
    assert logging.getLogger().level == logging.ERROR
