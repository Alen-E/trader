"""
Phase 0 ID Generation Utilities

Unique ID generation for requests, transactions, etc.
"""

import uuid
import secrets
from typing import Optional


def generate_request_id() -> str:
    """
    Generate a unique request ID.

    Returns:
        UUID4 as string
    """
    return str(uuid.uuid4())


def generate_correlation_id() -> str:
    """
    Generate a unique correlation ID for request tracing.

    Returns:
        32-character hex string
    """
    return secrets.token_hex(16)


def generate_transaction_id() -> str:
    """
    Generate a unique transaction ID.

    Returns:
        UUID4 as string
    """
    return str(uuid.uuid4())


def generate_session_id() -> str:
    """
    Generate a unique session ID.

    Returns:
        32-character hex string
    """
    return secrets.token_hex(16)


def is_valid_uuid(value: str) -> bool:
    """
    Check if string is valid UUID.

    Args:
        value: String to validate

    Returns:
        True if valid UUID format
    """
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError, TypeError):
        return False


def is_valid_correlation_id(value: str) -> bool:
    """
    Check if string is valid correlation ID (hex string).

    Args:
        value: String to validate

    Returns:
        True if valid correlation ID format
    """
    if not isinstance(value, str):
        return False

    if len(value) != 32:
        return False

    try:
        int(value, 16)
        return True
    except ValueError:
        return False
