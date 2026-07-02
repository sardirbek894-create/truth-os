"""KOMPONENT 2 -- Texture / anti-spoofing analysis.

Two independent paths are provided:

* **YO'L A (default, ~95%)** -- pure-Python analysis combining a Local Binary
  Pattern (LBP) histogram with the Laplacian variance (image sharpness). The
  sharpness threshold adapts to scene brightness so it stays reliable in both
  dark and bright conditions. No ML is used.

* **YO'L B (optional, ~99%)** -- feeds a 64x64 grayscale crop to an
  EfficientNet-Lite ONNX model for a learned real/spoof decision.
"""

from __future__ import annotations

import io
import math
import struct
from pathlib import Path
from typing import List, Optional

import numpy as np

from app.utils.logger import get_logger

logger = get_logger(__name__)

# --- Path A constants ---------------------------------------------------------
BASE_LAPLACIAN_THRESHOLD: float = 15.0     # base sharpness threshold @128 brightness
REFERENCE_BRIGHTNESS: float = 128.0        # mid-gray reference for normalization
LBP_UNIFORMITY_MIN: float = 0.15           # min share of "uniform" LBP bins for real skin

# --- Path B constants ---------------------------------------------------------
_WEIGHTS_PATH = Path(__file__).parent / "weights" / "texture_efficientnet.onnx"
_INPUT_SIZE: int = 64

# Lazily-initialised ONNX session (import is optional).
_ort_session = None  # type: ignore[var-annotated]


def _decode_lbp_hist(lbp_hist: bytes) -> np.ndarray:
    """Decode a raw LBP histogram from bytes into a normalized float array.

    Accepts either a packed array of little-endian ``float32`` values or, as a
    fallback, a byte histogram (each byte is a bin count).

    Args:
        lbp_hist: Raw LBP histogram bytes.

    Returns:
        A 1D normalized ``float64`` numpy array (sums to 1.0). Empty array if
        decoding fails.
    """
    if not lbp_hist:
        return np.zeros(0, dtype=np.float64)

    try:
        if len(lbp_hist) % 4 == 0:
            count = len(lbp_hist) // 4
            values = np.array(
                struct.unpack(f"<{count}f", lbp_hist), dtype=np.float64
            )
        else:
            values = np.frombuffer(lbp_hist, dtype=np.uint8).astype(np.float64)
    except (struct.error, ValueError) as exc:
        logger.warning("lbp_decode_failed", error=str(exc))
        return np.zeros(0, dtype=np.float64)

    total = values.sum()
    if total <= 0:
        return np.zeros_like(values)
    return values / total


def _lbp_uniformity(hist: np.ndarray) -> float:
    """Estimate the fraction of energy in "uniform" LBP bins.

    Real skin produces more uniform micro-texture patterns than printed or
    screen-replayed surfaces. We approximate uniformity as the mass held by
    the strongest bins (concentration of the distribution).

    Args:
        hist: Normalized LBP histogram.

    Returns:
        A float in ``0.0-1.0``. Higher means more uniform / skin-like.
    """
    if hist.size == 0:
        return 0.0
    # Concentration in the top ~30% of bins by magnitude.
    sorted_bins = np.sort(hist)[::-1]
    top_n = max(1, int(math.ceil(sorted_bins.size * 0.3)))
    return float(sorted_bins[:top_n].sum())


def texture_score_path_a(
    lbp_hist: bytes, laplacian_var: float, brightness: float
) -> dict:
    """YO'L A -- LBP + brightness-normalized Laplacian variance (no ML).

    A live face has both micro-texture (a well-populated, moderately uniform
    LBP histogram) and sharpness above a brightness-adaptive threshold. Screen
    replays are typically blurry / moire-heavy, while prints lack fine texture.

    The sharpness threshold scales with brightness::

        threshold = 15.0 * (brightness / 128.0)

    so darker (noisier) frames are judged more leniently and bright frames more
    strictly.

    Args:
        lbp_hist: Raw LBP histogram bytes.
        laplacian_var: Variance of the Laplacian (sharpness) of the frame.
        brightness: Mean brightness of the frame (0-255).

    Returns:
        Dict with ``score`` (0.0-1.0), ``confidence`` (0-100), ``reason`` (str).
    """
    try:
        brightness = float(max(1.0, min(255.0, brightness)))
        threshold = BASE_LAPLACIAN_THRESHOLD * (brightness / REFERENCE_BRIGHTNESS)

        hist = _decode_lbp_hist(lbp_hist)
        uniformity = _lbp_uniformity(hist)

        # Sharpness sub-score: ratio of measured variance to adaptive threshold.
        sharpness_ratio = laplacian_var / threshold if threshold > 0 else 0.0
        sharpness_score = min(1.0, sharpness_ratio)

        # Texture sub-score: how skin-like the LBP distribution looks.
        if uniformity <= 0.0:
            texture_sub = 0.0
        elif uniformity < LBP_UNIFORMITY_MIN:
            texture_sub = uniformity / LBP_UNIFORMITY_MIN * 0.5
        else:
            texture_sub = min(1.0, 0.5 + (uniformity - LBP_UNIFORMITY_MIN))

        # Combine: sharpness is the stronger anti-replay signal.
        score = round(0.6 * sharpness_score + 0.4 * texture_sub, 4)
        score = max(0.0, min(1.0, score))

        # Confidence grows with distance from the decision boundary (0.5).
        confidence = round(min(100.0, abs(score - 0.5) * 200.0), 2)

        verdict = "REAL" if score >= 0.5 else "FAKE"
        reason = (
            f"TEXTURE_A {verdict}: laplacian_var={laplacian_var:.2f} "
            f"threshold={threshold:.2f} (brightness={brightness:.0f}), "
            f"lbp_uniformity={uniformity:.3f}"
        )

        logger.info(
            "texture_score_path_a",
            score=score,
            confidence=confidence,
            laplacian_var=laplacian_var,
            threshold=round(threshold, 3),
            brightness=brightness,
            uniformity=round(uniformity, 4),
        )

        return {"score": score, "confidence": confidence, "reason": reason}

    except Exception as exc:  # noqa: BLE001
        logger.error("texture_score_path_a_error", error=str(exc))
        return {"score": 0.0, "confidence": 0.0, "reason": f"TEXTURE_A ERROR: {exc}"}


def _get_ort_session():
    """Lazily create and cache the ONNX Runtime session for Path B.

    Returns:
        An ``onnxruntime.InferenceSession`` instance, or ``None`` if ONNX
        Runtime or the weights file is unavailable.
    """
    global _ort_session
    if _ort_session is not None:
        return _ort_session

    try:
        import onnxruntime as ort  # local import: optional dependency
    except ImportError:
        logger.warning("onnxruntime_unavailable")
        return None

    if not _WEIGHTS_PATH.exists():
        logger.warning("texture_weights_missing", path=str(_WEIGHTS_PATH))
        return None

    try:
        _ort_session = ort.InferenceSession(
            str(_WEIGHTS_PATH), providers=["CPUExecutionProvider"]
        )
        logger.info("texture_onnx_loaded", path=str(_WEIGHTS_PATH))
    except Exception as exc:  # noqa: BLE001
        logger.error("texture_onnx_load_failed", error=str(exc))
        _ort_session = None
    return _ort_session


def _load_grayscale_64(image_data: bytes) -> Optional[np.ndarray]:
    """Decode raw image bytes into a normalized 64x64 grayscale array.

    Tries Pillow first; falls back to interpreting the bytes as a raw
    64x64 grayscale buffer.

    Args:
        image_data: Encoded image bytes (PNG/JPEG) or raw 64x64 buffer.

    Returns:
        A ``(1, 1, 64, 64)`` float32 array in ``0.0-1.0`` range, or ``None``.
    """
    try:
        from PIL import Image  # local import: optional dependency

        img = Image.open(io.BytesIO(image_data)).convert("L").resize(
            (_INPUT_SIZE, _INPUT_SIZE)
        )
        arr = np.asarray(img, dtype=np.float32) / 255.0
    except Exception:  # noqa: BLE001 - fall back to raw buffer
        expected = _INPUT_SIZE * _INPUT_SIZE
        if len(image_data) < expected:
            return None
        arr = (
            np.frombuffer(image_data[:expected], dtype=np.uint8)
            .astype(np.float32)
            .reshape(_INPUT_SIZE, _INPUT_SIZE)
            / 255.0
        )
    return arr.reshape(1, 1, _INPUT_SIZE, _INPUT_SIZE)


def texture_score_path_b(image_data: bytes) -> dict:
    """YO'L B -- EfficientNet-Lite ONNX texture classifier (optional).

    Resizes the input to a 64x64 grayscale tensor and runs it through the
    ONNX model at ``app/models/weights/texture_efficientnet.onnx``. The model
    output is interpreted as a real/spoof probability.

    Args:
        image_data: Encoded image bytes (or a raw 64x64 grayscale buffer).

    Returns:
        Dict with ``score`` (0.0-1.0), ``confidence`` (0-100), ``reason`` (str).
        Falls back to a neutral score when ONNX/weights are unavailable.
    """
    session = _get_ort_session()
    if session is None:
        return {
            "score": 0.5,
            "confidence": 0.0,
            "reason": "TEXTURE_B UNAVAILABLE: ONNX runtime or weights missing",
        }

    try:
        tensor = _load_grayscale_64(image_data)
        if tensor is None:
            return {
                "score": 0.0,
                "confidence": 0.0,
                "reason": "TEXTURE_B ERROR: could not decode image",
            }

        input_name = session.get_inputs()[0].name
        outputs = session.run(None, {input_name: tensor})
        raw = np.asarray(outputs[0]).ravel()

        # Interpret model output: 2-class softmax or single sigmoid logit.
        if raw.size >= 2:
            exp = np.exp(raw[:2] - np.max(raw[:2]))
            probs = exp / exp.sum()
            score = float(probs[1])  # index 1 == "real"
        else:
            score = float(1.0 / (1.0 + math.exp(-raw[0])))

        score = round(max(0.0, min(1.0, score)), 4)
        confidence = round(abs(score - 0.5) * 200.0, 2)
        verdict = "REAL" if score >= 0.5 else "FAKE"
        reason = f"TEXTURE_B {verdict}: efficientnet_prob={score:.4f}"

        logger.info("texture_score_path_b", score=score, confidence=confidence)
        return {"score": score, "confidence": confidence, "reason": reason}

    except Exception as exc:  # noqa: BLE001
        logger.error("texture_score_path_b_error", error=str(exc))
        return {"score": 0.0, "confidence": 0.0, "reason": f"TEXTURE_B ERROR: {exc}"}
