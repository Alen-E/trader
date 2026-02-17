"""
Phase 0 Hashing Utilities

Request signing, payload hashing.
"""

import hashlib
import json
from typing import Any, Dict, Union


def hash_sha256(data: Union[str, bytes]) -> str:
    """
    Compute SHA256 hash of data.

    Args:
        data: String or bytes to hash

    Returns:
        Hex-encoded SHA256 hash
    """
    if isinstance(data, str):
        data = data.encode()

    return hashlib.sha256(data).hexdigest()


def hash_payload(payload: Dict[str, Any]) -> str:
    """
    Hash JSON payload (deterministic).

    Args:
        payload: Dictionary to hash

    Returns:
        Hex-encoded SHA256 hash of JSON representation

    Notes:
        Uses sorted keys for deterministic hashing
    """
    # Convert to sorted JSON for deterministic hash
    json_str = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hash_sha256(json_str)


def hash_list_of_items(items: list) -> str:
    """
    Hash a list of items.

    Args:
        items: List to hash

    Returns:
        Hex-encoded SHA256 hash

    Notes:
        Uses JSON representation for deterministic hashing
    """
    json_str = json.dumps(items, separators=(",", ":"))
    return hash_sha256(json_str)
