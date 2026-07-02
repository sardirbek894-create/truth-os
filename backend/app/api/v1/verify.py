"""POST /verify endpoint — main entry point for biometric verification.

Implements Zone 2 (HARD REJECT pipeline): five verifiers run concurrently and
any single failure yields a 403. CPU-bound synchronous verifiers are offloaded
to threads via ``asyncio.to_thread`` so the event loop is never blocked. Audit
logging is deferred to background tasks to keep the response path fast.
"""

import asyncio
import base64
from typing import Any, Optional

import aioredis
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.verifiers import (
    verify_jitter,
    verify_nonce,
    verify_rppg,
    verify_signature,
    verify_sanity,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["verification"])


class VerifyRequest(BaseModel):
    """Incoming verification payload."""

    did: str = Field(..., description="Decentralized identifier.")
    proof: str = Field(..., description="Base64-encoded Ed25519 signature.")
    public_key: str = Field(..., description="Base64-encoded Ed25519 public key.")
    signed_payload: str = Field(..., description="Base64-encoded signed payload.")
    nonce: str = Field(..., description="Single-use nonce string.")
    sanity_flag: str = Field(..., description="Client sanity flag.")
    jitter_val: int = Field(..., description="Client jitter value (may be negative).")
    elapsed_sec: int = Field(..., description="Elapsed seconds for jitter digest.")
    session_secret: str = Field(..., description="Base64-encoded session secret.")
    delay1: float = Field(..., description="First rPPG delay in milliseconds.")
    delay2: float = Field(..., description="Second rPPG delay in milliseconds.")


class VerifyResponse(BaseModel):
    """Response returned when all verifiers pass."""

    did: str
    verified: bool
    zone: int = Field(default=2, description="Highest zone cleared.")


class _AuditLogger:
    """Minimal tamper-proof audit chain stub.

    The full chained implementation lands in a later part. ``record`` is safe
    to call from a background task and must never raise into the request path.
    """

    def record(self, **event: Any) -> None:
        """Append an event to the audit chain.

        Args:
            **event: Arbitrary structured audit fields.
        """
        logger.info("audit_record", **event)


_audit_logger = _AuditLogger()


async def get_redis() -> aioredis.Redis:
    """Provide an async Redis client dependency.

    Returns:
        A connected async Redis client instance.
    """
    return aioredis.from_url("redis://localhost:6379", decode_responses=False)


def get_audit_logger() -> _AuditLogger:
    """Provide the audit logger dependency.

    Returns:
        The shared audit logger instance.
    """
    return _audit_logger


def _decode_b64(value: str, field: str) -> bytes:
    """Decode a base64 field, raising 400 on malformed input.

    Args:
        value: The base64-encoded string.
        field: Field name used in the error detail.

    Returns:
        The decoded raw bytes.

    Raises:
        HTTPException: 400 if the value is not valid base64.
    """
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, TypeError) as exc:
        logger.warning("b64_decode_failed", field=field, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed base64 in field '{field}'.",
        ) from exc


def _audit_reject(did: str, reason: str) -> None:
    """Record a rejection to the audit chain from a background task.

    Args:
        did: The identifier associated with the rejected request.
        reason: Human-readable rejection reason.
    """
    try:
        _audit_logger.record(event="HARD_REJECT", did=did, reason=reason)
    except Exception as exc:  # noqa: BLE001 - background audit must not raise
        logger.error("reject_audit_failed", did=did, error=str(exc))


@router.post("/verify", response_model=VerifyResponse)
async def verify(
    request: VerifyRequest,
    background_tasks: BackgroundTasks,
    redis_client: aioredis.Redis = Depends(get_redis),
    audit_logger: _AuditLogger = Depends(get_audit_logger),
) -> VerifyResponse:
    """Run the HARD REJECT pipeline and return the verification result.

    Decodes base64 fields, runs all five verifiers concurrently, and rejects
    the request with 403 if any verifier fails.

    Args:
        request: The parsed verification request.
        background_tasks: FastAPI background task queue for audit logging.
        redis_client: Async Redis client for nonce verification.
        audit_logger: Tamper-proof audit chain logger.

    Returns:
        A VerifyResponse with ``verified=True`` when all checks pass.

    Raises:
        HTTPException: 400 for malformed input, 403 for any verifier failure.
    """
    logger.info("verify_start", did=request.did, nonce=request.nonce)

    # 1. Decode base64 fields.
    proof = _decode_b64(request.proof, "proof")
    public_key = _decode_b64(request.public_key, "public_key")
    signed_payload = _decode_b64(request.signed_payload, "signed_payload")
    session_secret = _decode_b64(request.session_secret, "session_secret")

    # 2. Run all verifiers concurrently. Sync CPU-bound verifiers are
    #    offloaded to threads; the async nonce verifier runs on the loop.
    results = await asyncio.gather(
        asyncio.to_thread(verify_signature, signed_payload, proof, public_key),
        verify_nonce(request.nonce, redis_client),
        asyncio.to_thread(
            verify_jitter, request.jitter_val, request.elapsed_sec, session_secret
        ),
        asyncio.to_thread(
            verify_sanity, request.sanity_flag, request.did, audit_logger
        ),
        asyncio.to_thread(verify_rppg, request.delay1, request.delay2),
        return_exceptions=True,
    )

    checks = ("signature", "nonce", "jitter", "sanity", "cross_correlation")
    failed: Optional[str] = None

    for name, result in zip(checks, results):
        if isinstance(result, Exception):
            logger.error("verifier_exception", check=name, error=str(result))
            failed = name
            break
        if result is not True:
            logger.warning("verifier_failed", check=name)
            failed = name
            break

    # 3. Any failure => hard reject.
    if failed is not None:
        reason = f"Verification failed at stage: {failed}."
        background_tasks.add_task(_audit_reject, request.did, reason)
        logger.info("verify_rejected", did=request.did, stage=failed)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reason)

    # 4. All passed (Zone 3 continues in Part 2).
    background_tasks.add_task(
        _audit_logger.record, event="ZONE2_PASS", did=request.did
    )
    logger.info("verify_passed", did=request.did)
    return VerifyResponse(did=request.did, verified=True, zone=2)
