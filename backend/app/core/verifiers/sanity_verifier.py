"""Sanity flag verification with tamper-proof audit logging.

A sanity flag of ``FAIL`` triggers an immediate hard reject and records the
event to the tamper-proof audit chain. Audit logging must never raise into the
verification path, so all audit exceptions are swallowed.
"""

from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)

_SANITY_FAIL = "FAIL"


def verify_sanity(sanity_flag: str, did: str, audit_logger: Any) -> bool:
    """Check the sanity flag and audit any failure.

    Args:
        sanity_flag: The sanity flag string from the client.
        did: The decentralized identifier associated with the request.
        audit_logger: An object exposing a ``record`` method for the
            tamper-proof audit chain.

    Returns:
        True if the sanity flag is not ``FAIL``, otherwise False.
    """
    if sanity_flag == _SANITY_FAIL:
        try:
            audit_logger.record(
                event="SANITY_FAIL",
                did=did,
                reason="Client reported sanity failure (hard reject).",
            )
        except Exception as exc:  # noqa: BLE001 - audit must never break verify
            logger.error("sanity_audit_failed", did=did, error=str(exc))
        logger.warning("sanity_hard_reject", did=did)
        return False

    logger.debug("sanity_ok", did=did)
    return True
