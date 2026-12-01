"""Shared helper functions for the test suite."""

from datetime import date, timedelta


def days_from_today(days: int) -> date:
    """Return a date a given number of days from today."""
    return date.today() + timedelta(days=days)
