"""🔥 TRAP #2 tests: rPPG deterministic scorer.

Valid physiological window: 5.0 <= delay <= 15.0 (inclusive).
"""
from app.models.rppg import rppg_score


def test_rppg_both_in_range():
    result = rppg_score(7.5, 10.2)
    assert result["score"] == 1.0
    assert result["confidence"] == 100
    assert "REAL" in result["reason"]


def test_rppg_first_out_of_range():
    result = rppg_score(3.0, 7.5)
    assert result["score"] == 0.0
    assert "FAKE" in result["reason"]


def test_rppg_second_out_of_range():
    result = rppg_score(7.5, 20.0)
    assert result["score"] == 0.0


def test_rppg_both_out_of_range():
    result = rppg_score(2.0, 25.0)
    assert result["score"] == 0.0


def test_rppg_edge_cases():
    result = rppg_score(5.0, 10.0)
    assert result["score"] == 1.0
    result = rppg_score(10.0, 15.0)
    assert result["score"] == 1.0


def test_rppg_just_outside_edges():
    assert rppg_score(4.999, 10.0)["score"] == 0.0
    assert rppg_score(10.0, 15.001)["score"] == 0.0


def test_rppg_invalid_input():
    result = rppg_score(None, 7.5)
    assert result["score"] == 0.0
    assert "invalid" in result["reason"].lower()

    result = rppg_score("7.5", 7.5)
    assert result["score"] == 0.0

    result = rppg_score(7.5, None)
    assert result["score"] == 0.0
