"""Generic validation helpers — can be reused across any model/endpoint."""

import re
from datetime import date, datetime, timedelta, timezone


def is_valid_us_postcode(postcode: str) -> bool:
    return bool(re.match(r"^\d{5}(-\d{4})?$", postcode))


def is_valid_length(value: str, max_length: int) -> bool:
    return len(value) < max_length


def is_start_date_valid(start_date: date, reference: date | None = None) -> bool:
    """Returns True when start_date is at least 1 week after reference (defaults to today)."""
    ref = reference or datetime.now(timezone.utc).date()
    return start_date >= ref + timedelta(weeks=1)
