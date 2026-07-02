"""ZONE 3: Server-side AI models for Tabiy ID Olympus Engine v9.0.

Exposes the four scoring components used by the decision engine:

* :func:`liveness_score`   -- KOMPONENT 1 (blink / head-pose liveness)
* :func:`texture_score_path_a` / :func:`texture_score_path_b` -- KOMPONENT 2
* :func:`rppg_score`       -- KOMPONENT 3 (deterministic rPPG delay check)
* :func:`multimod_score`   -- KOMPONENT 4 (audio / SynthID / WebGL)
"""

from app.models.liveness import (
    calculate_ear,
    calculate_head_pose,
    liveness_score,
)
from app.models.texture import (
    texture_score_path_a,
    texture_score_path_b,
)
from app.models.rppg import rppg_score
from app.models.multimod import (
    check_synthid,
    check_audio_deepfake,
    check_webgl_fingerprint,
    multimod_score,
)

__all__ = [
    # liveness
    "calculate_ear",
    "calculate_head_pose",
    "liveness_score",
    # texture
    "texture_score_path_a",
    "texture_score_path_b",
    # rppg
    "rppg_score",
    # multimod
    "check_synthid",
    "check_audio_deepfake",
    "check_webgl_fingerprint",
    "multimod_score",
]
