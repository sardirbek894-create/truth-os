"""Soft-voting decision engine tests: 4 models vote REAL/FAKE."""
from app.services.decision_engine import decision_engine


def test_decision_4_real():
    result = decision_engine(
        {"score": 0.9, "confidence": 90},
        {"score": 0.8, "confidence": 85},
        {"score": 1.0, "confidence": 100},
        {"score": 0.7, "confidence": 75},
    )
    assert result["verdict"] == "VERIFIED"
    assert result["confidence"] >= 70


def test_decision_3_real_1_fake():
    result = decision_engine(
        {"score": 0.9, "confidence": 90},
        {"score": 0.8, "confidence": 85},
        {"score": 1.0, "confidence": 100},
        {"score": 0.3, "confidence": 30},
    )
    assert result["verdict"] == "VERIFIED"
    assert result["votes"]["multimod"] == "FAKE"


def test_decision_2_real_2_fake():
    result = decision_engine(
        {"score": 0.9, "confidence": 90},
        {"score": 0.8, "confidence": 85},
        {"score": 0.2, "confidence": 20},
        {"score": 0.3, "confidence": 30},
    )
    assert result["verdict"] == "MANUAL_REVIEW"
    assert result["confidence"] == 50


def test_decision_1_real_3_fake():
    result = decision_engine(
        {"score": 0.9, "confidence": 90},
        {"score": 0.2, "confidence": 20},
        {"score": 0.2, "confidence": 20},
        {"score": 0.3, "confidence": 30},
    )
    assert result["verdict"] == "REJECTED"


def test_decision_0_real_4_fake():
    result = decision_engine(
        {"score": 0.1, "confidence": 10},
        {"score": 0.2, "confidence": 20},
        {"score": 0.0, "confidence": 0},
        {"score": 0.3, "confidence": 30},
    )
    assert result["verdict"] == "REJECTED"
    assert all(vote == "FAKE" for vote in result["votes"].values())


def test_decision_hard_reject_short_circuit():
    result = decision_engine({}, {}, {}, {}, hard_reject_passed=False)
    assert result["verdict"] == "REJECTED"
    assert "HARD REJECT" in result["reason"]
