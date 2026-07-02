"""Cross-correlation (rPPG) delay verification.

Validates that both measured delays fall within the physiologically plausible
5-15 ms window used to detect replayed or synthetic biometric signals.
"""

from app.utils.logger import get_logger

logger = get_logger(__name__)

_MIN_DELAY_MS = 5.0
_MAX_DELAY_MS = 15.0


def verify_rppg(delay1: float, delay2: float) -> bool:
    """Verify that both rPPG delays fall within the accepted range.

    Args:
        delay1: First measured delay in milliseconds.
        delay2: Second measured delay in milliseconds.

    Returns:
        True if both delays are within [5.0, 15.0] ms inclusive, otherwise
        False.
    """
    try:
        d1 = float(delay1)
        d2 = float(delay2)
        result = (
            _MIN_DELAY_MS <= d1 <= _MAX_DELAY_MS
            and _MIN_DELAY_MS <= d2 <= _MAX_DELAY_MS
        )
        if not result:
            logger.warning("rppg_out_of_range", delay1=d1, delay2=d2)
        return result
    except (TypeError, ValueError) as exc:
        logger.warning("rppg_invalid_input", error=str(exc))
        return False
