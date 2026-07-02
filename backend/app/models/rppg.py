"""KOMPONENT 3 -- rPPG deterministic liveness check.

.. important::
   This module contains **no ML and no AI**. It is a pure, deterministic
   binary threshold check on two pulse-propagation delay measurements.
   Because it is deterministic, its confidence is always exactly 100% --
   there is no probabilistic "95-97%" involved.

Both ``delay1`` and ``delay2`` must fall inside the physiologically-plausible
window ``[5.0, 15.0]`` (in the caller's unit, e.g. milliseconds or frames).
A genuine remote-photoplethysmography signal produces delays inside this band;
replays / static images do not.
"""

from __future__ import annotations

from app.utils.logger import get_logger

logger = get_logger(__name__)

DELAY_MIN: float = 5.0
DELAY_MAX: float = 15.0


def rppg_score(delay1: float, delay2: float) -> dict:
    """Deterministically classify an rPPG sample as REAL or FAKE.

    Both delays must satisfy ``5.0 <= delay <= 15.0``:

    * Both in range  -> REAL, ``score = 1.0``, ``confidence = 100``.
    * Otherwise      -> FAKE, ``score = 0.0``, ``confidence = 100``.

    Args:
        delay1: First measured pulse-propagation delay.
        delay2: Second measured pulse-propagation delay.

    Returns:
        Dict with ``score`` (0.0 or 1.0), ``confidence`` (always 100),
        ``reason`` (str).
    """
    try:
        d1 = float(delay1)
        d2 = float(delay2)
    except (TypeError, ValueError) as exc:
        logger.error("rppg_score_invalid_input", error=str(exc))
        return {
            "score": 0.0,
            "confidence": 100,
            "reason": f"RPPG FAKE: invalid delay values ({delay1!r}, {delay2!r})",
        }

    d1_ok = DELAY_MIN <= d1 <= DELAY_MAX
    d2_ok = DELAY_MIN <= d2 <= DELAY_MAX
    is_real = d1_ok and d2_ok

    score = 1.0 if is_real else 0.0
    verdict = "REAL" if is_real else "FAKE"
    reason = (
        f"RPPG {verdict} (deterministic): "
        f"delay1={d1:.2f} ({'in' if d1_ok else 'out of'} range), "
        f"delay2={d2:.2f} ({'in' if d2_ok else 'out of'} range), "
        f"window=[{DELAY_MIN}, {DELAY_MAX}]"
    )

    logger.info(
        "rppg_score",
        score=score,
        confidence=100,
        delay1=d1,
        delay2=d2,
        verdict=verdict,
    )

    return {"score": score, "confidence": 100, "reason": reason}
