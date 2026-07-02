"""Jitter verification with correct handling of negative values.

The received value encodes a parity bit derived server-side from a SHA-256
digest. The base value is recovered by removing the last bit, which must work
correctly for negative integers as well.
"""

import hashlib

from app.utils.logger import get_logger

logger = get_logger(__name__)


def verify_jitter(received_val: int, elapsed_sec: int, session_secret: bytes) -> bool:
    """Verify the jitter parity bit against a server-computed value.

    The base value is the received value with its least-significant bit
    cleared. For negative odd numbers this subtracts one (e.g. ``-49 -> -50``),
    matching the client encoding scheme.

    Args:
        received_val: The jitter value received from the client (may be negative).
        elapsed_sec: Elapsed seconds included in the digest input.
        session_secret: The per-session secret bytes.

    Returns:
        True if the recovered base value plus the server jitter bit equals the
        received value, otherwise False.
    """
    try:
        # 1. Base value (remove last bit, works for negative numbers).
        if received_val % 2 == 0:
            base_val = received_val
        else:
            base_val = received_val - 1  # -49 -> -50, 49 -> 48

        # 2. Server computes jitter.
        data = f"{base_val}{elapsed_sec}{session_secret.hex()}".encode()
        server_jitter = hashlib.sha256(data).digest()[0] & 0x01

        # 3. Match check.
        matched = (base_val + server_jitter) == received_val
        if not matched:
            logger.warning(
                "jitter_mismatch",
                received_val=received_val,
                base_val=base_val,
                server_jitter=server_jitter,
                expected=base_val + server_jitter,
            )
        return matched
    except (TypeError, ValueError, AttributeError) as exc:
        logger.warning("jitter_error", error=str(exc))
        return False
