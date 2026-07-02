"""🔥 Full /verify endpoint integration tests.

External dependencies (Redis, DB, signature crypto) are patched.
"""
import base64
from contextlib import ExitStack
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VERIFY_MODULE = "app.api.v1.verify"  # ✅ TO'G'RI!


def make_verify_payload(**overrides):
    """Build a structurally valid /verify request body."""
    payload = {
        "did": "did:tabiy:integration-test",
        "proof": base64.b64encode(b"signature_bytes_32").decode(),
        "public_key": base64.b64encode(b"public_key_32_bytes........").decode(),
        "signed_payload": base64.b64encode(b"payload_bytes_32_bytes").decode(),
        "nonce": "test-nonce-abc123",
        "sanity_flag": "OK",
        "jitter_val": 48,
        "elapsed_sec": 123,
        "session_secret": base64.b64encode(b"secret32bytes".ljust(32, b"0")).decode(),
        "delay1": 7.5,
        "delay2": 10.2,
    }
    payload.update(overrides)
    return payload


def patch_happy_path(stack: ExitStack, **overrides):
    defaults = {
        "signature_ok": True,
        "nonce_value": b"test-nonce-abc123",
        "jitter_ok": True,
        "sanity_ok": True,
        "rppg_ok": True,
    }
    defaults.update(overrides)

    stack.enter_context(patch(
        f"{VERIFY_MODULE}.verify_signature", return_value=defaults["signature_ok"]))
    stack.enter_context(patch(
        f"{VERIFY_MODULE}.verify_jitter", return_value=defaults["jitter_ok"]))
    stack.enter_context(patch(
        f"{VERIFY_MODULE}.verify_sanity", return_value=defaults["sanity_ok"]))
    stack.enter_context(patch(
        f"{VERIFY_MODULE}.verify_rppg", return_value=defaults["rppg_ok"]))

    redis_mock = AsyncMock()
    redis_mock.get = AsyncMock(return_value=defaults["nonce_value"])
    redis_mock.delete = AsyncMock(return_value=1)
    stack.enter_context(patch(f"{VERIFY_MODULE}.get_redis", return_value=redis_mock))

    # Mock audit logger
    audit_mock = AsyncMock()
    stack.enter_context(patch(f"{VERIFY_MODULE}.get_audit_logger", return_value=audit_mock))
    return redis_mock, audit_mock


def test_verify_valid_request():
    with ExitStack() as stack:
        patch_happy_path(stack)
        response = client.post("/api/v1/verify", json=make_verify_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["verified"] is True
    assert body["zone"] == 2


def test_verify_invalid_signature():
    with ExitStack() as stack:
        patch_happy_path(stack, signature_ok=False)
        response = client.post("/api/v1/verify", json=make_verify_payload())

    assert response.status_code == 403
    assert "signature" in response.json()["detail"]


def test_verify_expired_nonce():
    with ExitStack() as stack:
        patch_happy_path(stack, nonce_value=None)
        response = client.post("/api/v1/verify", json=make_verify_payload())

    assert response.status_code == 403
    assert "nonce" in response.json()["detail"]


def test_verify_jitter_mismatch():
    with ExitStack() as stack:
        patch_happy_path(stack, jitter_ok=False)
        response = client.post("/api/v1/verify", json=make_verify_payload())

    assert response.status_code == 403
    assert "jitter" in response.json()["detail"]


def test_verify_sanity_fail():
    """🔥 TRAP #1: sanity_flag='FAIL' -> 403 + audit record."""
    with ExitStack() as stack:
        redis_mock, audit_mock = patch_happy_path(stack, sanity_ok=False)
        response = client.post(
            "/api/v1/verify",
            json=make_verify_payload(sanity_flag="FAIL")
        )

    assert response.status_code == 403
    assert "sanity" in response.json()["detail"]
    assert audit_mock.record.called, "SANITY_FAIL must be audit-logged"
    call_kwargs = audit_mock.record.call_args.kwargs
    assert call_kwargs.get("event") == "SANITY_FAIL" or "sanity" in str(call_kwargs).lower()


def test_verify_rppg_out_of_range():
    with ExitStack() as stack:
        patch_happy_path(stack, rppg_ok=False)
        response = client.post(
            "/api/v1/verify",
            json=make_verify_payload(delay1=2.0, delay2=25.0)
        )

    assert response.status_code == 403
    assert "rppg" in response.json()["detail"]


def test_verify_missing_fields():
    response = client.post("/api/v1/verify", json={})
    assert response.status_code in (400, 422)


def test_verify_missing_signature_field():
    payload = make_verify_payload()
    del payload["proof"]
    response = client.post("/api/v1/verify", json=payload)
    assert response.status_code in (400, 422)


def test_verify_malformed_base64():
    with ExitStack() as stack:
        patch_happy_path(stack)
        response = client.post(
            "/api/v1/verify",
            json=make_verify_payload(proof="!!!not-base64!!!")
        )
    assert response.status_code in (400, 422)
