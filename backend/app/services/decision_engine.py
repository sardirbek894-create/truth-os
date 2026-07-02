"""ZONE 4 -- Soft-voting decision engine.

Aggregates the four independent component scores (liveness, texture, rPPG,
multimodal) into a single verdict using a majority soft-vote:

* A component "votes REAL" when its ``score >= 0.5``.
* ``>= 3`` REAL votes  -> ``VERIFIED``  (target reliability 99.6%).
* ``== 2`` REAL votes  -> ``MANUAL_REVIEW``.
* ``<= 1`` REAL votes  -> ``REJECTED``.

If the upstream hard-reject pipeline (Zone 2, from Part 1) did not pass, the
engine short-circuits to an immediate ``REJECTED``.
"""

from __future__ import annotations

from typing import Dict, List

from app.utils.logger import get_logger

logger = get_logger(__name__)

REAL_THRESHOLD: float = 0.5
VOTES_FOR_VERIFIED: int = 3
VOTES_FOR_REVIEW: int = 2

VERDICT_VERIFIED: str = "VERIFIED"
VERDICT_MANUAL_REVIEW: str = "MANUAL_REVIEW"
VERDICT_REJECTED: str = "REJECTED"


def _safe_score(component: dict, name: str) -> float:
    """Extract and clamp a component score, defaulting to 0.0 on error.

    Args:
        component: Component result dict expected to contain a ``score`` key.
        name: Component name, used for logging.

    Returns:
        The clamped score in ``0.0-1.0``.
    """
    try:
        score = float(component.get("score", 0.0))
    except (TypeError, ValueError, AttributeError) as exc:
        logger.warning("decision_engine_bad_score", component=name, error=str(exc))
        return 0.0
    return max(0.0, min(1.0, score))


def decision_engine(
    liveness: dict,
    texture: dict,
    rppg: dict,
    multimod: dict,
    hard_reject_passed: bool = True,
) -> dict:
    """Run soft-voting over the four AI components to produce a final verdict.

    Args:
        liveness: Result from :func:`app.models.liveness.liveness_score`.
        texture: Result from :func:`app.models.texture.texture_score_path_a` 
            or :func:`app.models.texture.texture_score_path_b`.
        rppg: Result from :func:`app.models.rppg.rppg_score`.
        multimod: Result from :func:`app.models.multimod.multimod_score`.
        hard_reject_passed: Whether Zone 2 (HARD REJECT) passed. If ``False``,
            the engine returns ``REJECTED`` immediately.

    Returns:
        Dict with keys:
            * ``verdict`` (str): one of ``VERIFIED``, ``MANUAL_REVIEW``, ``REJECTED``.
            * ``confidence`` (float): 0-100% confidence in the verdict.
            * ``reason`` (str): human-readable explanation.
            * ``votes`` (dict): breakdown of component votes.
            * ``scores`` (dict): raw component scores.
    """
    # 1. Hard reject short-circuit
    if not hard_reject_passed:
        logger.info(
            "decision_engine_hard_reject_short_circuit",
            verdict=VERDICT_REJECTED,
            reason="hard_reject_pipeline_failed",
        )
        return {
            "verdict": VERDICT_REJECTED,
            "confidence": 100.0,
            "reason": "HARD REJECT: Zone 2 pipeline did not pass.",
            "votes": {},
            "scores": {},
        }

    # 2. Extract scores
    scores = {
        "liveness": _safe_score(liveness, "liveness"),
        "texture": _safe_score(texture, "texture"),
        "rppg": _safe_score(rppg, "rppg"),
        "multimod": _safe_score(multimod, "multimod"),
    }

    # 3. Count REAL votes (score >= REAL_THRESHOLD)
    votes: Dict[str, bool] = {}
    for name, score in scores.items():
        votes[name] = score >= REAL_THRESHOLD

    real_count = sum(1 for v in votes.values() if v)
    total = len(scores)

    # 4. Determine verdict
    if real_count >= VOTES_FOR_VERIFIED:
        verdict = VERDICT_VERIFIED
        confidence = min(100.0, 70.0 + (real_count / total) * 30.0)
        reason = f"Soft voting: {real_count}/{total} components voted REAL (>= {VOTES_FOR_VERIFIED})"
    elif real_count >= VOTES_FOR_REVIEW:
        verdict = VERDICT_MANUAL_REVIEW
        confidence = 50.0
        reason = f"Soft voting: {real_count}/{total} components voted REAL — manual review required."
    else:
        verdict = VERDICT_REJECTED
        confidence = min(100.0, 60.0 + ((total - real_count) / total) * 40.0)
        reason = f"Soft voting: {real_count}/{total} components voted REAL (< {VOTES_FOR_REVIEW})"

    # 5. Build detailed summary
    votes_summary = {
        name: "REAL" if passed else "FAKE" for name, passed in votes.items()
    }

    logger.info(
        "decision_engine_result",
        verdict=verdict,
        confidence=round(confidence, 2),
        real_count=real_count,
        total=total,
        votes=votes_summary,
        scores={k: round(v, 4) for k, v in scores.items()},
    )

    return {
        "verdict": verdict,
        "confidence": round(confidence, 2),
        "reason": reason,
        "votes": votes_summary,
        "scores": {k: round(v, 4) for k, v in scores.items()},
    }
