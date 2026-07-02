"""Ed25519 signature verification.

Provides synchronous signature verification for the HARD REJECT pipeline
(Zone 2). Any invalid or malformed input results in a rejection rather than
an exception, ensuring the caller can treat verification as a boolean gate.
"""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.utils.logger import get_logger

logger = get_logger(__name__)


def verify_signature(payload: bytes, signature: bytes, public_key: bytes) -> bool:
    """Verify an Ed25519 signature over a payload.

    Args:
        payload: The raw bytes that were signed.
        signature: The raw 64-byte Ed25519 signature.
        public_key: The raw 32-byte Ed25519 public key.

    Returns:
        True if the signature is valid for the given payload and key,
        otherwise False.
    """
    try:
        key = Ed25519PublicKey.from_public_bytes(public_key)
        key.verify(signature, payload)
        logger.debug("signature_verified", result=True)
        return True
    except InvalidSignature:
        logger.warning("signature_invalid")
        return False
    except (ValueError, TypeError) as exc:
        logger.warning("signature_malformed", error=str(exc))
        return False
