"""
Phase 0 Deterministic Time Utilities

All timestamps are UTC, ISO8601.
Support for injectable clock (testing).
No direct datetime.now() usage elsewhere.
Millisecond precision.
"""

from datetime import datetime, timezone
from typing import Optional, Callable


# Global clock provider (can be injected for testing)
_clock_provider: Optional[Callable[[], datetime]] = None


def set_clock_provider(provider: Callable[[], datetime]) -> None:
    """
    Set custom clock provider for testing.

    Args:
        provider: Callable that returns current datetime in UTC
    """
    global _clock_provider
    _clock_provider = provider


def reset_clock() -> None:
    """Reset to system clock (for testing)."""
    global _clock_provider
    _clock_provider = None


def get_current_time_utc() -> datetime:
    """
    Get current time in UTC.

    Returns:
        datetime in UTC timezone

    Notes:
        - Always UTC
        - ISO8601 format
        - Millisecond precision
        - Uses injected provider if set (for testing)
    """
    if _clock_provider is not None:
        return _clock_provider()
    return datetime.now(timezone.utc)


def get_current_timestamp_ms() -> int:
    """
    Get current time as milliseconds since epoch.

    Returns:
        Integer milliseconds since Unix epoch (UTC)
    """
    return int(get_current_time_utc().timestamp() * 1000)


def get_current_timestamp_s() -> int:
    """
    Get current time as seconds since epoch.

    Returns:
        Integer seconds since Unix epoch (UTC)
    """
    return int(get_current_time_utc().timestamp())


def utc_iso8601(dt: Optional[datetime] = None) -> str:
    """
    Format datetime as ISO8601 with Z suffix.

    Args:
        dt: datetime to format (default: now)

    Returns:
        ISO8601 string with Z suffix (e.g., "2026-01-07T15:30:45.123000Z")
    """
    if dt is None:
        dt = get_current_time_utc()

    # Ensure UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    elif dt.tzinfo != timezone.utc:
        dt = dt.astimezone(timezone.utc)

    return dt.isoformat() + "Z"


def utc_iso8601_no_microseconds(dt: Optional[datetime] = None) -> str:
    """
    Format datetime as ISO8601 without microseconds.

    Args:
        dt: datetime to format (default: now)

    Returns:
        ISO8601 string without microseconds (e.g., "2026-01-07T15:30:45Z")
    """
    if dt is None:
        dt = get_current_time_utc()

    # Ensure UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    elif dt.tzinfo != timezone.utc:
        dt = dt.astimezone(timezone.utc)

    # Remove microseconds
    dt = dt.replace(microsecond=0)
    return dt.isoformat() + "Z"


def parse_iso8601(iso_string: str) -> datetime:
    """
    Parse ISO8601 string to datetime.

    Args:
        iso_string: ISO8601 formatted string

    Returns:
        datetime object in UTC

    Raises:
        ValueError: If string is not valid ISO8601
    """
    # Remove trailing Z if present
    if iso_string.endswith("Z"):
        iso_string = iso_string[:-1] + "+00:00"

    dt = datetime.fromisoformat(iso_string)

    # Ensure UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    elif dt.tzinfo != timezone.utc:
        dt = dt.astimezone(timezone.utc)

    return dt


def elapsed_ms(start: datetime, end: Optional[datetime] = None) -> int:
    """
    Calculate elapsed milliseconds between two datetimes.

    Args:
        start: Start datetime
        end: End datetime (default: now)

    Returns:
        Milliseconds elapsed
    """
    if end is None:
        end = get_current_time_utc()

    delta = end - start
    return int(delta.total_seconds() * 1000)


def elapsed_s(start: datetime, end: Optional[datetime] = None) -> float:
    """
    Calculate elapsed seconds between two datetimes.

    Args:
        start: Start datetime
        end: End datetime (default: now)

    Returns:
        Seconds elapsed (float)
    """
    if end is None:
        end = get_current_time_utc()

    delta = end - start
    return delta.total_seconds()
