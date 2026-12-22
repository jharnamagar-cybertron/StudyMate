"""
utils/auth_helpers.py
Small helpers that protect pages:
  - login_required: only logged-in, active users can open the page
  - admin_required: only logged-in, active admins can open the page

Both helpers check the DATABASE on every request, not just the session cookie.
This means that if an account is deactivated or an admin is changed to a
student, it takes effect immediately instead of at their next login.
(Review issue #1, S2)
"""
from functools import wraps

from flask import flash, redirect, session, url_for

from db import fetch_one


def get_current_user():
    """
    Look up the logged-in user in the database.

    Returns the user's row (id, role, is_active) if they still exist and are
    active. Otherwise clears the session and returns None.
    """
    user_id = session.get("user_id")
    if user_id is None:
        return None

    # Parameterised query (%s) to prevent SQL injection
    user = fetch_one(
        "SELECT id, role, is_active FROM users WHERE id = %s",
        (user_id,),
    )

    # Account deleted or deactivated: log them out completely
    if user is None or not user["is_active"]:
        session.clear()
        return None

    # Keep the session role in step with the database
    # (so the navbar shows the right links after a role change)
    session["role"] = user["role"]
    return user


def _send_to_login(message):
    """Show a message and redirect to the login page."""
    flash(message, "warning")
    return redirect(url_for("auth.login"))


def login_required(view_function):
    """Allow only logged-in, active users."""

    @wraps(view_function)  # keeps the original function's name for Flask
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return _send_to_login("Please log in to continue.")

        user = get_current_user()
        if user is None:
            return _send_to_login(
                "Your account is no longer active. Please contact an admin."
            )

        return view_function(*args, **kwargs)

    return wrapper


def admin_required(view_function):
    """Allow only logged-in, active admins. Students go back to their dashboard."""

    @wraps(view_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return _send_to_login("Please log in to continue.")

        user = get_current_user()
        if user is None:
            return _send_to_login(
                "Your account is no longer active. Please contact an admin."
            )

        # Check the role from the DATABASE, not from the cookie
        if user["role"] != "admin":
            flash("You do not have permission to open that page.", "danger")
            return redirect(url_for("student.dashboard"))

        return view_function(*args, **kwargs)

    return wrapper