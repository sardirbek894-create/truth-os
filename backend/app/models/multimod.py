"""KOMPONENT 4 -- Multimodal anti-spoofing (target accuracy 95%).

Combines three independent signals:

* **SynthID** -- detects Google DeepMind audio watermarks (a positive hit is
  a hard FAKE). Uses lightweight pattern matching here; the full detector is
  delivered in a later part.
* **Audio deepfake** -- MFCC-based analysis to flag ElevenLabs / Tortoise-TTS
  synthesis artifacts. Uses ``librosa`` when available, else a numpy fallback.
* **WebGL fingerprint** -- flags browser-environment anomalies typical of
  headless / virtualized attack rigs.
"""

from __future__ import annotations

import io
import math
from typing import List

import numpy as np

from app.utils.logger import get_logger

logger = get_logger(__name__)

# SynthID watermark signature markers (placeholder pattern matching).
_SYNTHID_MARKERS: tuple[bytes, ...] = (b"SynthID", b"SYNTHID", b"\x53\x49\x44\x57")

# Suspicious WebGL renderer/vendor substrings (headless / virtual GPUs).
_WEBGL_SUSPICIOUS: tuple[str, ...] = (
    "swiftshader",
    "llvmpipe",
    "virtualbox",
    "vmware",
    "mesa offscreen",
    "google inc. (google)",
)


def check_synthid(audio_data: bytes) -> dict:
    """Detect a Google DeepMind SynthID watermark in audio bytes.

    This uses simple signature pattern matching as a first-pass detector; the
    full spectral SynthID decoder is implemented in a later part.

    Args:
        audio_data: Raw audio bytes.

    Returns:
        Dict with ``detected`` (bool) and ``confidence`` (0-100).
    """
    if not audio_data:
        return {"detected": False, "confidence": 0}

    try:
        detected = any(marker in audio_data for marker in _SYNTHID_MARKERS)
        confidence = 100 if detected else 0
        logger.info("check_synthid", detected=detected, confidence=confidence)
        return {"detected": detected, "confidence": confidence}
    except Exception as exc:  # noqa: BLE001
        logger.error("check_synthid_error", error=str(exc))
        return {"detected": False, "confidence": 0}


def _extract_mfcc(audio_data: bytes) -> np.ndarray:
    """Extract MFCC-like features from audio bytes.

    Prefers ``librosa`` for true MFCCs; otherwise falls back to a numpy-only
    approximation using framed log-energy / spectral statistics.

    Args:
        audio_data: Raw audio bytes (WAV or raw PCM16).

    Returns:
        A 1D feature vector. Empty array if extraction fails.
    """
    # --- Attempt 1: librosa ---------------------------------------------
    try:
        import librosa  # local import: optional dependency

        y, sr = librosa.load(io.BytesIO(audio_data), sr=16000, mono=True)
        if y.size == 0:
            return np.zeros(0, dtype=np.float64)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        return mfcc.mean(axis=1).astype(np.float64)
    except Exception:  # noqa: BLE001 - fall through to numpy path
        pass

    # --- Attempt 2: numpy fallback --------------------------------------
    try:
        samples = np.frombuffer(audio_data, dtype=np.int16).astype(np.float64)
        if samples.size == 0:
            return np.zeros(0, dtype=np.float64)
        samples /= 32768.0

        frame_len = 512
        n_frames = max(1, samples.size // frame_len)
        feats: List[float] = []
        for i in range(min(n_frames, 32)):
            frame = samples[i * frame_len : (i + 1) * frame_len]
            if frame.size == 0:
                continue
            energy = float(np.mean(frame ** 2))
            feats.append(math.log(energy + 1e-9))
        return np.array(feats, dtype=np.float64) if feats else np.zeros(0)
    except Exception as exc:  # noqa: BLE001
        logger.warning("mfcc_fallback_failed", error=str(exc))
        return np.zeros(0, dtype=np.float64)


def check_audio_deepfake(audio_data: bytes) -> dict:
    """Detect synthetic-speech artifacts using MFCC statistics.

    Synthetic TTS engines (ElevenLabs, Tortoise-TTS) tend to produce audio with
    unnaturally low temporal variance in their cepstral features. We flag such
    over-smoothness as a deepfake indicator.

    Args:
        audio_data: Raw audio bytes.

    Returns:
        Dict with ``score`` (0.0-1.0, higher = more likely real),
        ``confidence`` (0-100), ``reason`` (str).
    """
    if not audio_data:
        return {"score": 0.0, "confidence": 0.0, "reason": "AUDIO ERROR: empty input"}

    try:
        feats = _extract_mfcc(audio_data)
        if feats.size == 0:
            return {
                "score": 0.0,
                "confidence": 0.0,
                "reason": "AUDIO ERROR: no features extracted",
            }

        variance = float(np.var(feats))
        # Natural speech has richer cepstral variance than synthetic speech.
        # Map variance onto a 0-1 "realness" score with a soft saturation.
        score = round(1.0 - math.exp(-variance / 2.0), 4)
        score = max(0.0, min(1.0, score))
        confidence = round(min(100.0, abs(score - 0.5) * 200.0), 2)

        verdict = "REAL" if score >= 0.5 else "FAKE(synthetic)"
        reason = f"AUDIO {verdict}: mfcc_variance={variance:.4f}"

        logger.info(
            "check_audio_deepfake",
            score=score,
            confidence=confidence,
            variance=round(variance, 4),
        )
        return {"score": score, "confidence": confidence, "reason": reason}

    except Exception as exc:  # noqa: BLE001
        logger.error("check_audio_deepfake_error", error=str(exc))
        return {"score": 0.0, "confidence": 0.0, "reason": f"AUDIO ERROR: {exc}"}


def check_webgl_fingerprint(webgl_data: str) -> dict:
    """Detect browser-environment anomalies from a WebGL fingerprint string.

    Headless browsers and virtualized rigs commonly expose software renderers
    (SwiftShader, llvmpipe) or virtual GPU vendors. Their presence lowers the
    "real environment" score.

    Args:
        webgl_data: Client WebGL fingerprint string (renderer/vendor info).

    Returns:
        Dict with ``score`` (0.0-1.0, higher = more likely a real browser),
        ``confidence`` (0-100), ``reason`` (str).
    """
    try:
        if not webgl_data or not isinstance(webgl_data, str):
            return {
                "score": 0.0,
                "confidence": 50.0,
                "reason": "WEBGL SUSPICIOUS: missing fingerprint",
            }

        haystack = webgl_data.lower()
        hits = [m for m in _WEBGL_SUSPICIOUS if m in haystack]

        if hits:
            score = 0.0
            confidence = 90.0
            reason = f"WEBGL FAKE: suspicious renderer(s) {hits}"
        else:
            score = 1.0
            confidence = 80.0
            reason = "WEBGL REAL: no environment anomalies detected"

        logger.info(
            "check_webgl_fingerprint",
            score=score,
            confidence=confidence,
            hits=hits,
        )
        return {"score": score, "confidence": confidence, "reason": reason}

    except Exception as exc:  # noqa: BLE001
        logger.error("check_webgl_fingerprint_error", error=str(exc))
        return {"score": 0.0, "confidence": 0.0, "reason": f"WEBGL ERROR: {exc}"}


def multimod_score(
    synthid_result: dict, audio_result: dict, webgl_result: dict
) -> dict:
    """Combine SynthID, audio, and WebGL signals into a single component score.

    Decision logic:

    * If SynthID is detected -> immediate FAKE (``score = 0.0``, 100%).
    * Otherwise -> weighted blend of the audio and WebGL scores
      (audio weighted higher as the stronger deepfake signal).

    Args:
        synthid_result: Output of :func:`check_synthid`.
        audio_result: Output of :func:`check_audio_deepfake`.
        webgl_result: Output of :func:`check_webgl_fingerprint`.

    Returns:
        Dict with ``score`` (0.0-1.0), ``confidence`` (0-100), ``reason`` (str).
    """
    try:
        if synthid_result.get("detected", False):
            reason = "MULTIMOD FAKE: SynthID watermark detected"
            logger.info("multimod_score", score=0.0, confidence=100, reason=reason)
            return {"score": 0.0, "confidence": 100, "reason": reason}

        audio_score = float(audio_result.get("score", 0.0))
        webgl_score = float(webgl_result.get("score", 0.0))

        score = round(0.6 * audio_score + 0.4 * webgl_score, 4)
        score = max(0.0, min(1.0, score))

        audio_conf = float(audio_result.get("confidence", 0.0))
        webgl_conf = float(webgl_result.get("confidence", 0.0))
        confidence = round((audio_conf + webgl_conf) / 2.0, 2)

        verdict = "REAL" if score >= 0.5 else "FAKE"
        reason = (
            f"MULTIMOD {verdict}: audio={audio_score:.3f}, "
            f"webgl={webgl_score:.3f}, synthid=clean"
        )

        logger.info("multimod_score", score=score, confidence=confidence, reason=reason)
        return {"score": score, "confidence": confidence, "reason": reason}

    except Exception as exc:  # noqa: BLE001
        logger.error("multimod_score_error", error=str(exc))
        return {"score": 0.0, "confidence": 0.0, "reason": f"MULTIMOD ERROR: {exc}"}
