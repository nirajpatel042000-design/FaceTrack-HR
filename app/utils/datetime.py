"""Timezone-safe datetime helpers.

The database columns are plain ``DATETIME`` values.  Storing naive UTC
datetimes keeps SQLite and MySQL behaviour identical and avoids the common
"can't compare offset-naive and offset-aware datetimes" error.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Return the current UTC time as a naive ``datetime``."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def as_naive_utc(value: datetime | None) -> datetime | None:
    """Normalise an aware datetime to naive UTC; leave naive values alone."""
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value
