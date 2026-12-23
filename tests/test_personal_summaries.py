"""
tests/test_personal_summaries.py
Personal summaries (Phase 11): a student's own summary is private,
and creating it never changes the shared summary.
"""
from unittest.mock import patch

from db import fetch_one, run_change

FAKE_MATERIAL = {"pdf_bytes": None, "text": "Some study notes.", "shortened": False}


def test_personal_summary_is_private_and_shared_summary_is_unchanged(client, login, ids):
    # The approved material already has a shared summary
    run_change("UPDATE materials SET summary = %s WHERE id = %s", ("The shared summary.", ids["approved"]))

    # Student Two is not the uploader, so they get "Generate my own summary"
    login("other@test.com")
    with patch("routes.ai.prepare_for_ai", return_value=FAKE_MATERIAL), \
         patch("services.ai_service.ask_gemini", return_value="My private summary."):
        response = client.post(f"/ai/materials/{ids['approved']}/my-summary", follow_redirects=True)

    assert response.status_code == 200
    assert b"My private summary." in response.data
    assert b"only you can see it" in response.data

    # The shared summary in the database is unchanged
    material = fetch_one("SELECT summary FROM materials WHERE id = %s", (ids["approved"],))
    assert material["summary"] == "The shared summary."

    # Another student (the uploader) can't see Student Two's personal summary
    client.post("/logout")
    login("student@test.com")
    page = client.get(f"/materials/{ids['approved']}").data
    assert b"My private summary." not in page
    assert b"The shared summary." in page


def test_regenerating_replaces_only_your_own_summary(client, login, ids):
    run_change("UPDATE materials SET summary = %s WHERE id = %s", ("The shared summary.", ids["approved"]))
    login("other@test.com")

    for text in ["First version.", "Second version."]:
        with patch("routes.ai.prepare_for_ai", return_value=FAKE_MATERIAL), \
             patch("services.ai_service.ask_gemini", return_value=text):
            client.post(f"/ai/materials/{ids['approved']}/my-summary")

    row = fetch_one(
        "SELECT summary FROM personal_summaries WHERE user_id = %s AND material_id = %s",
        (ids["other"], ids["approved"]),
    )
    assert row["summary"] == "Second version."   # one row, replaced (not two rows)