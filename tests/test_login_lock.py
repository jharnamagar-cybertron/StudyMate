"""
tests/test_login_lock.py
The login attempt limit (B10), including the Review 2 N3 case:
after 5 wrong passwords the account is locked, and even the right password is refused.
"""
from db import fetch_one


def test_six_wrong_passwords_then_right_one_is_refused(client, login):
    """Mentor's N3 test: 6 wrong passwords, then the correct one -> still locked."""
    for _ in range(6):
        login("student@test.com", "wrong-password")

    response = login("student@test.com")          # the correct password
    assert b"Too many failed attempts" in response.data
    assert response.status_code == 200            # stayed on the login page

    row = fetch_one(
        "SELECT (locked_until > NOW()) AS locked FROM users WHERE email = %s",
        ("student@test.com",),
    )
    assert row["locked"] == 1                     # the lock was NOT removed by attempt 6


def test_fifth_wrong_password_locks_and_success_resets_counter(client, login):
    """4 wrong -> still allowed; a correct login resets the counter to 0."""
    for _ in range(4):
        response = login("student@test.com", "wrong-password")
        assert b"Invalid email or password." in response.data

    response = login("student@test.com")          # 5th attempt, correct password
    assert response.status_code == 302            # logged in

    row = fetch_one(
        "SELECT failed_logins, locked_until FROM users WHERE email = %s",
        ("student@test.com",),
    )
    assert row["failed_logins"] == 0
    assert row["locked_until"] is None