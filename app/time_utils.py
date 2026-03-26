"""Small helpers for UTC timestamps."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def utc_now_naive() -> datetime:
    """Return a naive UTC timestamp for legacy stores that expect naive datetimes."""
    return utc_now().replace(tzinfo=None)
