"""
utils/calendar_helpers.py
Builds the small month calendar shown on the dashboards (UI redesign Step 3).

Python's built-in "calendar" module does the hard part: it tells us which
days belong to which week. We only add which days are marked (e.g. a quiz
was taken) and which day is today. No extra library is needed.
"""
import calendar
from datetime import date


def parse_month(text, today):
    """
    Turn "2026-12" (from the URL, e.g. /dashboard?month=2026-12) into (2026, 12).
    The text comes from the user, so anything unexpected falls back to this month.
    """
    try:
        year_text, month_text = text.split("-")
        year = int(year_text)
        month = int(month_text)
        if 2000 <= year <= 2100 and 1 <= month <= 12:
            return year, month
    except (AttributeError, ValueError):
        # AttributeError: no ?month= at all (text is None)
        # ValueError: not two numbers separated by "-"
        pass
    return today.year, today.month


def build_month(year, month, marked_days, today):
    """
    Return everything the calendar template needs:
      title     "December 2026"
      weeks     a list of weeks; each week is 7 days, Monday first.
                Each day is {"day": 23, "is_today": True, "marked": False};
                day 0 means an empty box (a day of the previous/next month).
      previous  "2026-11"  (for the < button)
      next      "2027-01"  (for the > button)
    marked_days is a set of day numbers, e.g. {22, 23}.
    """
    weeks = []
    for week in calendar.Calendar(firstweekday=0).monthdayscalendar(year, month):
        days = []
        for day_number in week:
            days.append({
                "day": day_number,
                "is_today": day_number != 0 and date(year, month, day_number) == today,
                "marked": day_number in marked_days,
            })
        weeks.append(days)

    # The month before and after (January goes back to December of last year)
    previous_year, previous_month = (year, month - 1) if month > 1 else (year - 1, 12)
    next_year, next_month = (year, month + 1) if month < 12 else (year + 1, 1)

    return {
        "title": date(year, month, 1).strftime("%B %Y"),
        "weeks": weeks,
        "previous": f"{previous_year:04d}-{previous_month:02d}",
        "next": f"{next_year:04d}-{next_month:02d}",
    }
