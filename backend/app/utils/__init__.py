"""Utility exports: logging and Prometheus metrics."""

from app.utils.logger import get_logger
from app.utils.metrics import (
    ACTIVE_SESSIONS,
    REQUEST_DURATION,
    REQUESTS_TOTAL,
    VERIFICATION_RESULTS,
    increment_verification,
    track_request,
)

__all__ = [
    "get_logger",
    "ACTIVE_SESSIONS",
    "REQUEST_DURATION",
    "REQUESTS_TOTAL",
    "VERIFICATION_RESULTS",
    "increment_verification",
    "track_request",
]
