"""🔥 TRAP #1 tests: jitter verifier with negative-number floor semantics.

The critical property: base_val must be computed with FLOOR division
(-49 -> -50), not truncation toward zero (-49 -> -48).
"""
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

from app.core.verifiers.jitter_verifier import verify_jitter


@contextmanager
def force_jitter(bit: int):
    """Patch hashlib.sha256 so server_jitter is deterministic."""
    with patch("app.core.verifiers.jitter_verifier.hashlib.sha256") as mock_sha256:
        mock_hash = MagicMock()
        mock_hash.digest.return_value = bytes([bit]) * 32
        mock_sha256.return_value = mock_hash
        yield


def test_jitter_positive_even():
    with force_jitter(0):
        assert verify_jitter(48, 123, b"secret") is True


def test_jitter_positive_odd():
    with force_jitter(1):
        assert verify_jitter(49, 123, b"secret") is True


def test_jitter_negative_even():
    with force_jitter(0):
        assert verify_jitter(-50, 123, b"secret") is True


def test_jitter_negative_odd():
    """🔥 KRITIK: -49 -> base=-50 -> -50+1 == -49 -> MATCH"""
    with force_jitter(1):
        assert verify_jitter(-49, 123, b"secret") is True


def test_jitter_mismatch():
    with force_jitter(0):
        assert verify_jitter(51, 123, b"secret") is False
        assert verify_jitter(-49, 123, b"secret") is False


def test_jitter_mismatch_forced_one():
    with force_jitter(1):
        assert verify_jitter(48, 123, b"secret") is False


def test_jitter_invalid_input():
    assert verify_jitter(None, 123, b"secret") is False
    assert verify_jitter("48", 123, b"secret") is False
    assert verify_jitter({}, 123, b"secret") is False
    assert verify_jitter([48], 123, b"secret") is False
