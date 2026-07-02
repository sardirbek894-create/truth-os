"""🔥 TRAP #4 tests: Delta Encoding's three ABS rules.

Rule 1: First frame is always ABS.
Rule 2: Frame after face-drop (999999) is ABS.
Rule 3: If delta payload > absolute payload → ABS.
"""
from app.core.face.DeltaEncoder import DeltaEncoder


def _flat_landmarks(x: float, y: float, n: int = 100):
    return [{"x": x, "y": y} for _ in range(n)]


def test_first_frame_absolute():
    encoder = DeltaEncoder()
    result = encoder.encode(_flat_landmarks(0.5, 0.5), True)
    assert result["type"] == "ABS"
    assert result["frame_index"] == 0


def test_face_drop_absolute():
    encoder = DeltaEncoder()
    encoder.encode(_flat_landmarks(0.5, 0.5), True)
    drop = encoder.encode([], False)
    assert 999999 in drop["data"]
    recovery = encoder.encode(_flat_landmarks(0.5, 0.5), True)
    assert recovery["type"] == "ABS"


def test_compression_absolute():
    encoder = DeltaEncoder()
    encoder.encode(_flat_landmarks(0.5, 0.5), True)
    result = encoder.encode(_flat_landmarks(0.9, 0.9), True)
    assert result["type"] == "ABS"


def test_delta_encoding_normal():
    encoder = DeltaEncoder()
    encoder.encode(_flat_landmarks(0.5, 0.5), True)
    result = encoder.encode(_flat_landmarks(0.51, 0.51), True)
    assert result["type"] == "DELTA"


def test_frame_index_increments():
    encoder = DeltaEncoder()
    first = encoder.encode(_flat_landmarks(0.5, 0.5), True)
    second = encoder.encode(_flat_landmarks(0.51, 0.51), True)
    assert second["frame_index"] == first["frame_index"] + 1


def test_delta_then_drop_then_abs_sequence():
    encoder = DeltaEncoder()
    assert encoder.encode(_flat_landmarks(0.5, 0.5), True)["type"] == "ABS"
    assert encoder.encode(_flat_landmarks(0.505, 0.505), True)["type"] == "DELTA"
    assert 999999 in encoder.encode([], False)["data"]
    assert encoder.encode(_flat_landmarks(0.5, 0.5), True)["type"] == "ABS"
