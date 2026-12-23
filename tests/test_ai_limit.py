"""
tests/test_ai_limit.py
The daily AI limit (B4, made atomic in Review 2 N2):
the 21st request of the day is refused and never reaches the AI.
"""
from unittest.mock import patch

from db import fetch_one, run_change

FAKE_MATERIAL = {"pdf_bytes": None, "text": "Some study notes.", "shortened": False}


def set_requests_used(user_id, count):
    """Pretend this student has already used `count` AI requests today."""
    run_change(
        "INSERT INTO ai_usage (user_id, used_on, request_count) VALUES (%s, CURDATE(), %s) "
        "ON DUPLICATE KEY UPDATE request_count = %s",
        (user_id, count, count),
    )


def ask(client, material_id):
    return client.post(
        f"/ai/materials/{material_id}/ask",
        data={"question": "What is an agent?"},
        follow_redirects=True,
    )


def test_last_request_allowed_then_limit_reached(client, login, ids):
    """Request 20 is allowed; request 21 is refused without calling the AI."""
    login("student@test.com")
    set_requests_used(ids["student"], 19)

    with patch("routes.ai.prepare_for_ai", return_value=FAKE_MATERIAL), \
         patch("services.ai_service.ask_gemini", return_value="An answer.") as fake_ai:
        first = ask(client, ids["approved"])     # request 20
        second = ask(client, ids["approved"])    # request 21

    assert b"An answer." in first.data
    assert b"reached today&#39;s limit" in second.data
    assert fake_ai.call_count == 1                # the 21st never reached the AI

    usage = fetch_one(
        "SELECT request_count FROM ai_usage WHERE user_id = %s AND used_on = CURDATE()",
        (ids["student"],),
    )
    assert usage["request_count"] == 20          # never goes above the limit


def test_admin_has_no_limit(client, login, ids):
    """Admins are never limited and get no ai_usage row."""
    login("admin@test.com")

    with patch("routes.ai.prepare_for_ai", return_value=FAKE_MATERIAL), \
         patch("services.ai_service.ask_gemini", return_value="An answer."):
        response = ask(client, ids["approved"])

    assert b"An answer." in response.data
    assert fetch_one("SELECT COUNT(*) AS total FROM ai_usage WHERE user_id = %s", (ids["admin"],))["total"] == 0