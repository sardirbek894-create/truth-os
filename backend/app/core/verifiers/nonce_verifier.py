"""Redis-backed nonce verification for replay protection.

A nonce is single-use. Verification atomically deletes the key; success means
the nonce existed and has now been consumed. Failure means it was already
consumed (replay) or expired.
"""

import aioredis
from aioredis.exceptions import RedisError

from app.utils.logger import get_logger

logger = get_logger(__name__)

_NONCE_PREFIX = "nonce:"


async def verify_nonce(nonce: str, redis_client: aioredis.Redis) -> bool:
    """Atomically check and consume a nonce in Redis.

    Uses ``DEL`` which returns the number of keys removed. A return value of 1
    means the nonce existed and is now consumed; 0 means it was missing
    (replay or expired).

    Args:
        nonce: The nonce string presented by the client.
        redis_client: An active async Redis client.

    Returns:
        True if the nonce existed and was consumed, otherwise False.
    """
    key = f"{_NONCE_PREFIX}{nonce}"
    try:
        deleted = await redis_client.delete(key)
        if deleted == 1:
            logger.debug("nonce_consumed", nonce=nonce)
            return True
        logger.warning("nonce_replay_or_expired", nonce=nonce)
        return False
    except RedisError as exc:
        logger.error("nonce_redis_error", nonce=nonce, error=str(exc))
        return False
