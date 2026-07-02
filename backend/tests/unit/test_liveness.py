"""🔥 TRAP #3 tests: liveness must use vertical_scale_change, NEVER the Z axis."""
from app.models.liveness import calculate_ear, calculate_head_pose, liveness_score

FACE_LANDMARK_COUNT = 478
LEFT_EYE_TOP, LEFT_EYE_BOTTOM = 159, 145
RIGHT_EYE_TOP, RIGHT_EYE_BOTTOM = 386, 374


def make_face(z: float = 0.0, x_shift: float = 0.0, eyes_closed: bool = False):
    landmarks = [
        {
            "x": round(0.30 + (i % 30) * 0.012 + x_shift, 5),
            "y": round(0.20 + (i // 30) * 0.035, 5),
            "z": z,
        }
        for i in range(FACE_LANDMARK_COUNT)
    ]
    if eyes_closed:
        landmarks[LEFT_EYE_TOP]["y"] = landmarks[LEFT_EYE_BOTTOM]["y"]
        landmarks[RIGHT_EYE_TOP]["y"] = landmarks[RIGHT_EYE_BOTTOM]["y"]
    return landmarks


def test_calculate_ear_only_xy():
    ear = calculate_ear(make_face(z=999.0))
    assert 0.0 <= ear <= 0.4


def test_calculate_ear_blink_lowers_value():
    ear_open = calculate_ear(make_face())
    ear_closed = calculate_ear(make_face(eyes_closed=True))
    assert ear_closed < ear_open


def test_head_pose_no_z():
    """🔥 KRITIK: Z-invariant + vertical_scale_change, NO pitch."""
    pose_z_high = calculate_head_pose(make_face(z=999.0))
    pose_z_zero = calculate_head_pose(make_face(z=0.0))

    assert "yaw" in pose_z_high
    assert "roll" in pose_z_high
    assert "vertical_scale_change" in pose_z_high
    assert "pitch" not in pose_z_high, "Pitch from Z is forbidden (TRAP #3)"

    assert pose_z_high["yaw"] == pose_z_zero["yaw"]
    assert pose_z_high["roll"] == pose_z_zero["roll"]
    assert pose_z_high["vertical_scale_change"] == pose_z_zero["vertical_scale_change"]


def test_liveness_score_3_blinks_required():
    frames = []
    for cycle in range(3):
        for _ in range(5):
            frames.append(make_face(x_shift=0.002 * cycle))
        for _ in range(2):
            frames.append(make_face(x_shift=0.002 * cycle, eyes_closed=True))
    for _ in range(5):
        frames.append(make_face(x_shift=0.006))

    result = liveness_score(frames)
    assert result["score"] >= 0.5
    assert result["confidence"] > 0


def test_liveness_score_too_few_blinks_fails():
    frames = [make_face() for _ in range(10)]
    frames += [make_face(eyes_closed=True) for _ in range(2)]
    frames += [make_face() for _ in range(10)]
    result = liveness_score(frames)
    assert result["score"] < 0.5


def test_liveness_score_static_face_fails():
    frames = [make_face() for _ in range(30)]
    result = liveness_score(frames)
    assert result["score"] < 0.5


def test_liveness_score_z_spoof_has_no_effect():
    static_result = liveness_score([make_face(z=0.0) for _ in range(30)])
    z_spoof_result = liveness_score([make_face(z=float(i)) for i in range(30)])
    assert z_spoof_result["score"] == static_result["score"]
