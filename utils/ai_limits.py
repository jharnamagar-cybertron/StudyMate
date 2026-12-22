"""
utils/ai_limits.py
Daily limit on AI requests for each student. (Review issue #1, B4)

Every AI request (summary, quiz, Ask My Notes) uses part of our free Gemini
quota. Without a limit, one student could use it all up for everyone.

How it works:
  - The ai_usage table has one row per student per day: (user_id, used_on, request_count)
  - Before calling the AI we check the count; after the check we add 1.
  - Admins have no limit.
"""
from flask import session

from db import fetch_one, run_change

DAILY_AI_LIMIT = 20


def is_admin():
    """True if the logged-in user is an admin (role is kept in step with the database by S2)."""
    return session.get("role") == "admin"


def ai_limit_reached(user_id):
    """Return True if this student has already used all of today's AI requests."""
    if is_admin():
        return False

    row = fetch_one(
        "SELECT request_count FROM ai_usage WHERE user_id = %s AND used_on = CURDATE()",
        (user_id,),
    )
    used_today = row["request_count"] if row else 0
    return used_today >= DAILY_AI_LIMIT


def record_ai_request(user_id):
    """Add 1 to this student's AI requests for today."""
    if is_admin():
        return

    # First request today: create the row with 1.
    # Later requests: the row already exists (same primary key), so add 1 instead.
    run_change(
        "INSERT INTO ai_usage (user_id, used_on, request_count) VALUES (%s, CURDATE(), 1) "
        "ON DUPLICATE KEY UPDATE request_count = request_count + 1",
        (user_id,),
    )