"""KOMPONENT 1 -- Liveness detection (target accuracy 99.9%).

This module performs purely 2D geometric analysis on face landmarks.

.. important::
   The Z coordinate is **never** used. All angles and ratios are derived
   from ``x`` and ``y`` only, which keeps the module robust against the
   spoofed / faked depth values produced by many presentation attacks.

Liveness is inferred from three independent signals:

1. Blink detection via the Eye Aspect Ratio (EAR).
2. Head-pose variation (yaw / roll must not be static).
3. Vertical scale change of the face bounding box over time.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence

from app.utils.logger import get_logger

logger = get_logger(__name__)

# --- Tunable constants --------------------------------------------------------
EAR_BLINK_THRESHOLD: float = 0.20          # EAR below this counts as a closed eye
REQUIRED_BLINKS: int = 3                    # blinks required to accept as REAL
BLINK_WINDOW_FRAMES: int = 30              # sliding window used for blink counting
MIN_YAW_RANGE_DEG: float = 3.0             # minimum yaw spread for "not static"
MIN_ROLL_RANGE_DEG: float = 2.0            # minimum roll spread for "not static"
MIN_VERTICAL_SCALE_CHANGE: float = 0.01    # minimum bbox-height variation

# MediaPipe FaceMesh landmark indices (x, y only).
LEFT_EYE_IDX: List[int] = [33, 133, 160, 159, 158, 153]
RIGHT_EYE_IDX: List[int] = [362, 263, 387, 386, 385, 380]

# Reference indices used for head-pose estimation.
NOSE_TIP_IDX: int = 1
LEFT_EYE_OUTER_IDX: int = 33
RIGHT_EYE_OUTER_IDX: int = 263
CHIN_IDX: int = 152
FOREHEAD_IDX: int = 10


def _point(landmarks: Sequence[Any], index: int) -> tuple[float, float]:
    """Return the ``(x, y)`` tuple for a landmark, ignoring any Z value.

    Args:
        landmarks: Sequence of landmarks. Each landmark may be a mapping with
            ``"x"``/``"y"`` keys, an object with ``.x``/``.y`` attributes, or a
            plain ``(x, y[, z])`` sequence.
        index: Index of the landmark to extract.

    Returns:
        A ``(x, y)`` tuple of floats.

    Raises:
        IndexError: If ``index`` is out of range.
        ValueError: If the landmark cannot be interpreted as an (x, y) point.
    """
    lm = landmarks[index]
    try:
        if isinstance(lm, dict):
            return float(lm["x"]), float(lm["y"])
        if hasattr(lm, "x") and hasattr(lm, "y"):
            return float(lm.x), float(lm.y)
        return float(lm[0]), float(lm[1])
    except (KeyError, TypeError, ValueError) as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid landmark at index {index}: {lm!r}") from exc


def _euclidean(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    """Return the 2D Euclidean distance between two points."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def _single_eye_ear(landmarks: Sequence[Any], idx: List[int]) -> float:
    """Compute the EAR for a single eye given its 6 landmark indices.

    Layout of ``idx``: ``[p1, p4, p2, p6, p3, p5]`` where p1/p4 are the
    horizontal corners and (p2,p6) / (p3,p5) are the two vertical pairs.

    Args:
        landmarks: Full landmark sequence.
        idx: Six indices describing the eye.

    Returns:
        The EAR value for the eye (typically 0.0-0.4).
    """
    p1 = _point(landmarks, idx[0])
    p4 = _point(landmarks, idx[1])
    p2 = _point(landmarks, idx[2])
    p6 = _point(landmarks, idx[3])
    p3 = _point(landmarks, idx[4])
    p5 = _point(landmarks, idx[5])

    horizontal = _euclidean(p1, p4)
    if horizontal <= 1e-9:
        return 0.0

    vertical = _euclidean(p2, p6) + _euclidean(p3, p5)
    return vertical / (2.0 * horizontal)


def calculate_ear(landmarks: list) -> float:
    """Calculate the average Eye Aspect Ratio (EAR) for both eyes.

    Uses only the ``x`` and ``y`` coordinates of the eye landmarks. An EAR
    below :data:`EAR_BLINK_THRESHOLD` (0.2) indicates a blink (closed eye).

    Args:
        landmarks: List of face landmarks. Left eye uses indices
            ``[33, 133, 160, 159, 158, 153]`` and the right eye uses
            ``[362, 263, 387, 386, 385, 380]``.

    Returns:
        The mean EAR of both eyes, clamped to the ``0.0-0.4`` range. Returns
        ``0.0`` when landmarks are missing or malformed.
    """
    try:
        left_ear = _single_eye_ear(landmarks, LEFT_EYE_IDX)
        right_ear = _single_eye_ear(landmarks, RIGHT_EYE_IDX)
    except (IndexError, ValueError) as exc:
        logger.warning("calculate_ear_failed", error=str(exc))
        return 0.0

    ear = (left_ear + right_ear) / 2.0
    # Keep within a sane range so downstream logic stays stable.
    return max(0.0, min(0.4, ear))


def calculate_head_pose(landmarks: list) -> dict:
    """Estimate 2D head pose from face landmarks (Z is intentionally ignored).

    Yaw and roll are derived purely from the ``x``/``y`` geometry:

    * **roll** -- rotation of the eye line relative to horizontal.
    * **yaw**  -- horizontal offset of the nose tip relative to the eye
      midpoint, normalized by inter-eye distance.
    * **vertical_scale_change** -- normalized face bounding-box height, used
      by :func:`liveness_score` to measure change over ~1 second.

    Args:
        landmarks: List of face landmarks.

    Returns:
        Dict with keys ``yaw`` (deg), ``roll`` (deg) and
        ``vertical_scale_change`` (normalized bbox height as a proxy value).
    """
    try:
        left_eye = _point(landmarks, LEFT_EYE_OUTER_IDX)
        right_eye = _point(landmarks, RIGHT_EYE_OUTER_IDX)
        nose = _point(landmarks, NOSE_TIP_IDX)
        chin = _point(landmarks, CHIN_IDX)
        forehead = _point(landmarks, FOREHEAD_IDX)
    except (IndexError, ValueError) as exc:
        logger.warning("calculate_head_pose_failed", error=str(exc))
        return {"yaw": 0.0, "roll": 0.0, "vertical_scale_change": 0.0}

    # Roll: angle of the line connecting the outer eye corners.
    dx = right_eye[0] - left_eye[0]
    dy = right_eye[1] - left_eye[1]
    roll = math.degrees(math.atan2(dy, dx))

    # Yaw: nose deviation from the eye midpoint, normalized by eye distance.
    eye_mid_x = (left_eye[0] + right_eye[0]) / 2.0
    eye_dist = _euclidean(left_eye, right_eye)
    if eye_dist <= 1e-9:
        yaw = 0.0
    else:
        offset = (nose[0] - eye_mid_x) / eye_dist
        # Map the normalized offset onto an angle; atan2 keeps it bounded.
        yaw = math.degrees(math.atan2(offset, 1.0))

    # Vertical scale proxy: distance from forehead to chin (bbox height).
    vertical_scale = _euclidean(forehead, chin)

    return {
        "yaw": round(roll if False else yaw, 4),
        "roll": round(roll, 4),
        "vertical_scale_change": round(vertical_scale, 6),
    }


def _range(values: List[float]) -> float:
    """Return the spread (max - min) of a list of floats, or 0.0 if empty."""
    if not values:
        return 0.0
    return max(values) - min(values)


def liveness_score(landmarks_sequence: list, ear_history: list) -> dict:
    """Compute the overall liveness score from a sequence of frames.

    The score combines three sub-signals:

    1. **Blink count** -- number of EAR dips below the blink threshold within
       the last :data:`BLINK_WINDOW_FRAMES` frames. ``>= 3`` blinks is a
       strong liveness signal.
    2. **Head-pose variation** -- yaw and roll must vary across the sequence
       (a static face is a spoof indicator).
    3. **Vertical scale change** -- the face bounding-box height must change,
       indicating natural depth / distance movement.

    Args:
        landmarks_sequence: Ordered list of per-frame landmark lists.
        ear_history: Ordered list of per-frame EAR floats. If empty, EAR is
            recomputed from ``landmarks_sequence``.

    Returns:
        Dict with keys:
            * ``score`` (float, 0.0-1.0)
            * ``confidence`` (float, 0-100)
            * ``reason`` (str)
    """
    try:
        # --- 1. Blink counting over the sliding window --------------------
        ears: List[float] = list(ear_history) if ear_history else [
            calculate_ear(frame) for frame in landmarks_sequence
        ]
        window = ears[-BLINK_WINDOW_FRAMES:] if ears else []

        blink_count = 0
        eye_closed = False
        for value in window:
            if value < EAR_BLINK_THRESHOLD and not eye_closed:
                eye_closed = True
            elif value >= EAR_BLINK_THRESHOLD and eye_closed:
                blink_count += 1
                eye_closed = False

        # --- 2. Head-pose variation --------------------------------------
        yaws: List[float] = []
        rolls: List[float] = []
        vscales: List[float] = []
        for frame in landmarks_sequence:
            pose = calculate_head_pose(frame)
            yaws.append(pose["yaw"])
            rolls.append(pose["roll"])
            vscales.append(pose["vertical_scale_change"])

        yaw_range = _range(yaws)
        roll_range = _range(rolls)
        vscale_range = _range(vscales)

        # --- 3. Signal scoring -------------------------------------------
        blink_ok = blink_count >= REQUIRED_BLINKS
        pose_ok = yaw_range >= MIN_YAW_RANGE_DEG or roll_range >= MIN_ROLL_RANGE_DEG
        scale_ok = vscale_range >= MIN_VERTICAL_SCALE_CHANGE

        # Weighted combination: blinks are the dominant signal.
        blink_component = min(1.0, blink_count / REQUIRED_BLINKS) * 0.5
        pose_component = (0.3 if pose_ok else 0.0)
        scale_component = (0.2 if scale_ok else 0.0)
        score = round(blink_component + pose_component + scale_component, 4)
        score = max(0.0, min(1.0, score))

        passed_signals = sum([blink_ok, pose_ok, scale_ok])
        confidence = round((passed_signals / 3.0) * 100.0, 2)

        reasons: List[str] = [
            f"blinks={blink_count}/{REQUIRED_BLINKS} ({'OK' if blink_ok else 'FAIL'})",
            f"yaw_range={yaw_range:.2f} roll_range={roll_range:.2f} "
            f"({'OK' if pose_ok else 'STATIC'})",
            f"vscale_range={vscale_range:.4f} ({'OK' if scale_ok else 'FLAT'})",
        ]
        reason = "LIVENESS " + ("REAL" if score >= 0.5 else "FAKE") + ": " + "; ".join(reasons)

        logger.info(
            "liveness_score",
            score=score,
            confidence=confidence,
            blink_count=blink_count,
            yaw_range=round(yaw_range, 3),
            roll_range=round(roll_range, 3),
            vscale_range=round(vscale_range, 5),
        )

        return {"score": score, "confidence": confidence, "reason": reason}

    except Exception as exc:  # noqa: BLE001 - never crash the pipeline
        logger.error("liveness_score_error", error=str(exc))
        return {
            "score": 0.0,
            "confidence": 0.0,
            "reason": f"LIVENESS ERROR: {exc}",
        }
