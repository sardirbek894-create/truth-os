"""Redis client factory and FastAPI dependency.

Nonces and rate-limit counters are stored in Redis. Responses are kept as raw
bytes (``decode_responses=False``) so callers can store binary payloads.
"""

from __future__ import annotations

from redis.asyncio import ConnectionPool, Redis

from app.config import get_settings


def get_redis_client(redis_url: str) -> Redis:
    """Create a Redis client backed by a bounded connection pool.

    Args:
        redis_url: The Redis connection URL.

    Returns:
        An async :class:`Redis` client with ``decode_responses=False`` and a
        connection pool capped at 50 connections.
    """
    pool = ConnectionPool.from_url(
        redis_url,
        max_connections=50,
        decode_responses=False,
        health_check_interval=30,
        socket_connect_timeout=5,
        socket_keepalive=True,
        retry_on_timeout=True,
    )
    return Redis(connection_pool=pool)


async def get_redis() -> Redis:
    """FastAPI dependency returning the shared Redis client.

    The client is created during the app lifespan and stored on
    ``app.state.redis``.

    Returns:
        The shared async :class:`Redis` client.

    Raises:
        RuntimeError: If the Redis client has not been initialised on the
            application state.
    """
    # Imported lazily to avoid a circular import with main.py.
    from app.main import app  # noqa: WPS433

    client: Redis | None = getattr(app.state, "redis", None)
    if client is None:
        # Fall back to constructing a client from settings if lifespan did not
        # run (for example, in certain test contexts).
        settings = get_settings()
        client = get_redis_client(settings.REDIS_URL)
        app.state.redis = client
    return client
