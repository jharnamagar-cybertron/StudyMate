"""
utils/auth_helpers.py
Small helpers that protect pages:
  - login_required: only logged-in users can open the page
  - admin_required: only admins can open the page
"""
from functools import wraps

from flask import flash, redirect, session, url_for


def login_required(view_function):
    """Send visitors to the login page if they are not logged in."""

    @wraps(view_function)  # keeps the original function's name for Flask
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_function(*args, **kwargs)

    return wrapper


def admin_required(view_function):
    """Allow only logged-in admins. Students are sent back to their dashboard."""

    @wraps(view_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))

        if session.get("role") != "admin":
            flash("You do not have permission to open that page.", "danger")
            return redirect(url_for("student.dashboard"))    

        return view_function(*args, **kwargs)

    return wrapper