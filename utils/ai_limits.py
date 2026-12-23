"""
utils/ai_limits.py
Daily limit on AI requests for each student. (Review issue #1, B4)

Every AI request (summary, quiz, Ask My Notes) uses part of our free Gemini
quota. Without a limit, one student could use it all up for everyone.

How it works:
  - The ai_usage table has one row per student per day: (user_id, used_on, request_count)
  - try_use_ai_request() checks the limit AND adds 1 in ONE UPDATE statement.
    (Review 2, N2: before, "check" and "add 1" were two separate steps, so many
    requests sent at the same moment could all pass the check.)
  - Admins have no limit.
"""
from flask import session

from db import run_change

DAILY_AI_LIMIT = 20


def is_admin():
    """True if the logged-in user is an admin (role is kept in step with the database by S2)."""
    return session.get("role") == "admin"


def try_use_ai_request(user_id):
    """
    Use one of this student's AI requests for today.
    Returns True if the request is allowed (and has been counted),
    or False if today's limit has already been reached.
    """
    if is_admin():
        return True

    # 1. Make sure today's row exists. INSERT IGNORE does nothing if it already does.
    run_change(
        "INSERT IGNORE INTO ai_usage (user_id, used_on, request_count) VALUES (%s, CURDATE(), 0)",
        (user_id,),
    )

    # 2. Add 1, but ONLY while still under the limit. MySQL updates the same row
    #    one request at a time, so even parallel requests can't go over the limit.
    rows_changed = run_change(
        "UPDATE ai_usage SET request_count = request_count + 1 "
        "WHERE user_id = %s AND used_on = CURDATE() AND request_count < %s",
        (user_id, DAILY_AI_LIMIT),
    )

    # 1 row changed = counted and allowed; 0 rows = the limit was already reached
    return rows_changed == 1