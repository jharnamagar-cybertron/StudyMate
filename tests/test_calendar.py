"""
tests/test_calendar.py
Tests for utils/calendar_helpers.py (UI redesign Step 3). No database needed.
"""
from datetime import date

from utils.calendar_helpers import build_month, parse_month

TODAY = date(2026, 12, 23)


def test_parse_month_accepts_a_valid_month():
    assert parse_month("2026-11", TODAY) == (2026, 11)


def test_parse_month_falls_back_to_this_month():
    """Missing or strange values from the URL must never cause an error."""
    for bad_value in [None, "", "hello", "2026-13", "2026-00", "1999-05", "2026-12-01"]:
        assert parse_month(bad_value, TODAY) == (2026, 12)


def test_build_month_marks_days_and_today():
    month = build_month(2026, 12, {22, 23}, TODAY)
    days = [day for week in month["weeks"] for day in week]

    assert month["title"] == "December 2026"
    assert all(len(week) == 7 for week in month["weeks"])
    assert days[0]["day"] == 0                 # 1 Dec 2026 is a Tuesday, so Monday is empty
    assert days[1]["day"] == 1
    assert [d["day"] for d in days if d["marked"]] == [22, 23]
    assert [d["day"] for d in days if d["is_today"]] == [23]
    assert month["previous"] == "2026-11"
    assert month["next"] == "2027-01"        # December -> January of next year
