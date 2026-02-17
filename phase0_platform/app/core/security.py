"""
Phase 0 Security Primitives

API key validation, HMAC signing, rate limit placeholders.
No OAuth, no JWT (yet).
Foundations only.
"""

import hmac
import hashlib
from typing import Optional, Dict, Any
from .exceptions import SecurityError, AuthenticationError


def extract_api_key(headers: Dict[str, str], header_name: str = "X-API-Key") -> str:
    """
    Extract API key from request headers.

    Args:
        headers: Request headers dict
        header_name: Name of the header containing API key

    Returns:
        API key value

    Raises:
        AuthenticationError: If API key missing or invalid
    """
    api_key = headers.get(header_name, "").strip()

    if not api_key:
        raise AuthenticationError(
            f"API key missing or empty in header '{header_name}'"
        )

    if len(api_key) < 32 or len(api_key) > 512:
        raise AuthenticationError(
            f"API key length invalid (must be 32-512 chars, got {len(api_key)})"
        )

    return api_key


def validate_api_key(api_key: str, expected_key: str) -> bool:
    """
    Validate API key against expected value (constant-time comparison).

    Args:
        api_key: Provided API key
        expected_key: Expected API key

    Returns:
        True if valid, False otherwise

    Notes:
        Uses constant-time comparison to prevent timing attacks
    """
    return hmac.compare_digest(api_key, expected_key)


def sign_payload(payload: str, secret: str, algorithm: str = "sha256") -> str:
    """
    Sign payload with HMAC.

    Args:
        payload: Payload to sign
        secret: Secret for HMAC
        algorithm: Hash algorithm (sha256, sha512)

    Returns:
        Hex-encoded HMAC signature

    Raises:
        SecurityError: If algorithm is invalid
    """
    if algorithm not in ["sha256", "sha512"]:
        raise SecurityError(f"Invalid algorithm: {algorithm}")

    if algorithm == "sha256":
        hash_obj = hashlib.sha256
    else:
        hash_obj = hashlib.sha512

    signature = hmac.new(
        secret.encode(), payload.encode(), digestmod=hash_obj
    ).hexdigest()

    return signature


def verify_signature(
    payload: str, signature: str, secret: str, algorithm: str = "sha256"
) -> bool:
    """
    Verify HMAC signature.

    Args:
        payload: Payload to verify
        signature: Provided signature (hex-encoded)
        secret: Secret for HMAC
        algorithm: Hash algorithm (sha256, sha512)

    Returns:
        True if signature valid

    Notes:
        Uses constant-time comparison
    """
    expected_signature = sign_payload(payload, secret, algorithm)
    return hmac.compare_digest(signature, expected_signature)


def rate_limit_check(
    client_id: str,
    limit_per_minute: int = 60,
    limit_per_hour: int = 1000,
) -> bool:
    """
    Check if client is within rate limits.

    PLACEHOLDER - Actual implementation requires Redis or similar.

    Args:
        client_id: Client identifier
        limit_per_minute: Requests per minute
        limit_per_hour: Requests per hour

    Returns:
        True if within limits

    Notes:
        This is a placeholder. Real implementation needs:
        - Redis for distributed rate limiting
        - Sliding window counters
        - TTL-based cleanup
    """
    # TODO: Implement with Redis
    return True


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """
    Hash password using PBKDF2.

    Args:
        password: Plain password
        salt: Optional salt (generated if not provided)

    Returns:
        Hash in format "salt:hash"

    Notes:
        NOT USED YET - Reserved for future auth implementation
    """
    import secrets
    import hashlib

    if salt is None:
        salt = secrets.token_hex(16)

    # PBKDF2 with 100k iterations
    hash_obj = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 100000
    )

    return f"{salt}:{hash_obj.hex()}"


def verify_password(password: str, hash_value: str) -> bool:
    """
    Verify password against hash.

    Args:
        password: Plain password to verify
        hash_value: Hash in format "salt:hash"

    Returns:
        True if password matches

    Notes:
        NOT USED YET - Reserved for future auth implementation
    """
    try:
        salt, hash_hex = hash_value.split(":")
        new_hash = hash_password(password, salt)
        return hmac.compare_digest(hash_value, new_hash)
    except (ValueError, AttributeError):
        return False
