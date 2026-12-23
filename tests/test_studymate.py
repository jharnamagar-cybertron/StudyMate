"""
tests/test_studymate.py
The automated tests asked for in review issue #1:
  1. login works (and a wrong password is refused)
  2. a pending material returns 404 to other students (viewing AND deleting)
  3. students cannot use admin pages
  4. quiz answers are scored correctly on the server
  5. a malformed AI reply is handled without crashing

Run them with:  pytest -v
"""
from unittest.mock import patch

from db import fetch_one, get_connection


def test_login(client, login):
    """1. A wrong password is refused; the right one opens the dashboard."""
    response = login("student@test.com", "wrong-password")
    assert b"Invalid email or password." in response.data

    response = login("student@test.com")
    assert response.status_code == 302                      # redirected...
    assert response.headers["Location"].endswith("/dashboard")  # ...to the dashboard

    assert client.get("/dashboard").status_code == 200


def test_pending_material_is_hidden_from_other_students(client, login, ids):
    """2. Another student gets 404 for a pending material, for viewing and deleting (B8)."""
    login("other@test.com")

    assert client.get(f"/materials/{ids['pending']}").status_code == 404
    assert client.post(f"/materials/{ids['pending']}/delete").status_code == 404

    # The material must still exist after the delete attempt
    assert fetch_one("SELECT id FROM materials WHERE id = %s", (ids["pending"],)) is not None

    # Approved materials are visible to everyone
    assert client.get(f"/materials/{ids['approved']}").status_code == 200


def test_student_cannot_use_admin_pages(client, login, ids):
    """3. Students are sent away from admin pages and cannot approve materials."""
    login("student@test.com")

    for url in ["/admin/", "/admin/materials", "/admin/users", "/admin/subjects"]:
        response = client.get(url)
        assert response.status_code == 302, url
        assert response.headers["Location"].endswith("/dashboard"), url

    client.post(f"/admin/materials/{ids['pending']}/approve")
    material = fetch_one("SELECT status FROM materials WHERE id = %s", (ids["pending"],))
    assert material["status"] == "pending"   # unchanged


def test_quiz_is_scored_on_the_server(client, login, ids):
    """4. 2 of 3 answers correct -> the saved score is 2 / 3."""
    # Make a quiz with 3 questions whose correct answers are A, B and C
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO quizzes (user_id, material_id, title) VALUES (%s, %s, 'Test quiz')",
                (ids["student"], ids["approved"]),
            )
            quiz_id = cursor.lastrowid
            question_ids = []
            for number, correct in enumerate(["A", "B", "C"], start=1):
                cursor.execute(
                    "INSERT INTO quiz_questions "
                    "(quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option) "
                    "VALUES (%s, %s, 'one', 'two', 'three', 'four', %s)",
                    (quiz_id, f"Question {number}?", correct),
                )
                question_ids.append(cursor.lastrowid)
        connection.commit()
    finally:
        connection.close()

    login("student@test.com")

    # Answer A, B, D: the first two are right, the last one is wrong
    answers = {f"answer_{qid}": letter for qid, letter in zip(question_ids, ["A", "B", "D"])}
    response = client.post(f"/quizzes/{quiz_id}/submit", data=answers)
    assert response.status_code == 302

    attempt = fetch_one(
        "SELECT score, total_questions FROM quiz_attempts WHERE quiz_id = %s", (quiz_id,)
    )
    assert attempt["score"] == 2
    assert attempt["total_questions"] == 3

    assert b"2 / 3" in client.get(f"/quizzes/{quiz_id}/result").data


def test_malformed_ai_reply_is_handled(client, login, ids):
    """5. If the AI sends {"questions": null}, the student sees a message, not a 500 error (B3)."""
    login("student@test.com")

    # Fake the prepared material and the AI reply, so no real file or Gemini call is needed
    fake_material = {"pdf_bytes": None, "text": "Some study notes about agents.", "shortened": False}
    with patch("routes.ai.prepare_for_ai", return_value=fake_material), \
         patch("services.ai_service.ask_gemini", return_value='{"questions": null}'):
        response = client.post(f"/ai/materials/{ids['approved']}/quiz", follow_redirects=True)

    assert response.status_code == 200
    assert b"wrong format" in response.data

    # No half-made quiz was saved
    assert fetch_one("SELECT COUNT(*) AS total FROM quizzes")["total"] == 0