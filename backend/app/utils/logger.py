"""Structlog-based JSON logging configuration.

Provides a single :func:`get_logger` entry point that configures structlog
once (idempotently) and returns a bound logger enriched with service and
version metadata.
"""

from __future__ import annotations

import logging
import os
import threading

import structlog

_CONFIGURE_LOCK = threading.Lock()
_CONFIGURED = False

_SERVICE_NAME = "tabiy-id-olympus"
_DEFAULT_LEVEL = "INFO"


def _resolve_level(level_name: str) -> int:
    """Convert a textual log level into a :mod:`logging` numeric level.

    Args:
        level_name: Level name such as ``"INFO"`` or ``"DEBUG"``.

    Returns:
        The numeric logging level, falling back to ``logging.INFO`` when the
        provided name is not recognised.
    """
    return logging.getLevelName(level_name.upper()) if isinstance(
        logging.getLevelName(level_name.upper()), int
    ) else logging.INFO


def _configure(level_name: str) -> None:
    """Configure structlog processors and the stdlib logging bridge.

    This function is idempotent; it only runs the underlying configuration a
    single time even under concurrent access.

    Args:
        level_name: The desired minimum log level as a string.
    """
    global _CONFIGURED

    with _CONFIGURE_LOCK:
        if _CONFIGURED:
            return

        numeric_level = _resolve_level(level_name)

        logging.basicConfig(
            format="%(message)s",
            level=numeric_level,
            handlers=[logging.StreamHandler()],
        )

        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )

        _CONFIGURED = True


def get_logger(name: str = "tabiy") -> structlog.BoundLogger:
    """Return a configured, bound structlog logger.

    The logger emits ISO-8601 timestamps, includes the log level, and renders
    every entry as JSON. Each logger is bound with ``service`` and ``version``
    fields for downstream aggregation.

    Args:
        name: Logical logger name, typically the module or component name.

    Returns:
        A :class:`structlog.BoundLogger` ready for structured logging.
    """
    level_name = os.getenv("LOG_LEVEL", _DEFAULT_LEVEL)
    _configure(level_name)

    version = os.getenv("APP_VERSION", "9.0.0")

    return structlog.get_logger(name).bind(
        service=_SERVICE_NAME,
        version=version,
        logger=name,
    )
