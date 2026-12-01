"""Dates as the cities publish them, turned into one thing: milliseconds since 1970 UTC.

ArcGIS sends numbers. Socrata sends text with no time zone, meaning the city's
own clock. Reading that text as UTC would move every request by several hours
and push some across a deadline, so the city's zone is always passed in.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

DAY_MS = 24 * 3600 * 1000


def to_ms(value: Any, tz: ZoneInfo) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace(" ", "T", 1)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        when = datetime.fromisoformat(text)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=tz)
    return int(when.timestamp() * 1000)


def start_of_day(ms: int, tz: ZoneInfo) -> int:
    """Midnight, on the city's clock, of the day `ms` falls in."""
    local = datetime.fromtimestamp(ms / 1000, tz).replace(hour=0, minute=0, second=0, microsecond=0)
    return int(local.timestamp() * 1000)


def local_text(ms: int, tz: ZoneInfo, sep: str = "T") -> str:
    """The city's wall-clock time as text, for filtering a Socrata date column."""
    return datetime.fromtimestamp(ms / 1000, tz).strftime(f"%Y-%m-%d{sep}%H:%M:%S")


def utc_text(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
