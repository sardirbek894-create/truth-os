"""Prometheus metrics definitions and helper functions.

Exposes counters, a histogram, and a gauge that describe HTTP traffic,
verification outcomes, and active session counts. Helper functions provide a
safe façade over label handling.
"""

from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# Total HTTP requests partitioned by method, endpoint, and status code.
REQUESTS_TOTAL: Counter = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

# HTTP request latency in seconds partitioned by method and endpoint.
REQUEST_DURATION: Histogram = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# Verification results partitioned by verdict and processing zone.
VERIFICATION_RESULTS: Counter = Counter(
    "verification_results_total",
    "Verification results",
    ["verdict", "zone"],
)

# Currently active sessions.
ACTIVE_SESSIONS: Gauge = Gauge(
    "active_sessions_total",
    "Active sessions count",
)


def increment_verification(verdict: str, zone: int) -> None:
    """Increment the verification results counter.

    Args:
        verdict: The verification outcome (for example ``"accept"`` or
            ``"reject"``).
        zone: The numeric pipeline zone that produced the verdict.
    """
    VERIFICATION_RESULTS.labels(verdict=str(verdict), zone=str(zone)).inc()


def track_request(method: str, endpoint: str, status: int, duration: float) -> None:
    """Record metrics for a completed HTTP request.

    Args:
        method: HTTP method, for example ``"GET"`` or ``"POST"``.
        endpoint: The route path or template that served the request.
        status: The HTTP status code returned to the client.
        duration: Request handling duration in seconds.
    """
    REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)
    REQUESTS_TOTAL.labels(
        method=method, endpoint=endpoint, status=str(status)
    ).inc()


def set_active_sessions(count: int) -> None:
    """Set the active sessions gauge to an absolute value.

    Args:
        count: The current number of active sessions.
    """
    ACTIVE_SESSIONS.set(count)
