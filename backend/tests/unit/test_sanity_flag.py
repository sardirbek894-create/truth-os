"""🔥 TRAP #1 tests: SANITY_FAIL must reject AND write an audit event."""
from app.core.verifiers.sanity_verifier import verify_sanity


class MockAuditLogger:
    def __init__(self):
        self.last_event = None
        self.call_count = 0

    def record(self, **kwargs):
        self.last_event = kwargs
        self.call_count += 1


def test_sanity_pass():
    logger = MockAuditLogger()
    assert verify_sanity("OK", "did:tabiy:123", logger) is True


def test_sanity_fail():
    """🔥 KRITIK: 'FAIL' -> False + audit event"""
    logger = MockAuditLogger()
    assert verify_sanity("FAIL", "did:tabiy:123", logger) is False
    assert logger.last_event is not None, "SANITY_FAIL must be audit-logged"
    assert logger.last_event["event"] == "SANITY_FAIL"
    assert logger.call_count >= 1


def test_sanity_empty():
    logger = MockAuditLogger()
    assert verify_sanity("", "did:tabiy:123", logger) is True


def test_sanity_malformed():
    logger = MockAuditLogger()
    assert verify_sanity("RANDOM", "did:tabiy:123", logger) is True
    assert verify_sanity("ok ", "did:tabiy:123", logger) is True


def test_sanity_fail_is_case_exact():
    logger = MockAuditLogger()
    assert verify_sanity("FAIL", "did:tabiy:999", logger) is False
    assert logger.last_event["event"] == "SANITY_FAIL"
