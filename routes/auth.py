"""
routes/auth.py
Authentication routes: register, login and logout.
These routes are grouped in a Flask Blueprint called "auth".

Login attempt limit (review issue #1, B10; made safe for parallel requests in Review 2, N3):
  every login attempt is COUNTED BEFORE the password is checked, in one UPDATE
  that only works while the account is not locked. The 5th attempt in a row locks
  the account for LOCK_MINUTES. Because MySQL updates one row at a time, even many
  attempts sent at the same moment can't get more than MAX_FAILED_LOGINS passwords
  checked. A correct password resets the counter.
"""
import re

import pymysql
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db import fetch_one, get_connection, run_change

auth_bp = Blueprint("auth", __name__)

# A simple pattern for checking email format: something@something.something
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8

# B10: login attempt limit
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15
LOCKED_MESSAGE = f"Too many failed attempts. Please try again in {LOCK_MINUTES} minutes."


def get_user_by_email(email):
    """Return the user row for this email, or None if no such user exists."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            # %s placeholder: PyMySQL safely escapes the value (prevents SQL injection)
            cursor.execute(
                "SELECT id, full_name, email, password_hash, role, is_active "
                "FROM users WHERE email = %s",
                (email,),
            )
            return cursor.fetchone()
    finally:
        connection.close()


def register_login_attempt(user_id):
    """
    Count one login attempt BEFORE the password is checked. (N3)
    Returns True if the attempt is allowed, False if the account is locked.

    One UPDATE does everything, so parallel requests can't slip through:
      - WHERE ... locked_until is empty or in the past: a locked account is never changed
      - the 5th attempt in a row sets locked_until = now + LOCK_MINUTES and
        starts the counter again from 0
      - otherwise locked_until is KEPT as it is (never set back to NULL here)
    Both IF(...) checks use the counter's value from BEFORE this update,
    because locked_until is set first and failed_logins is changed last.
    """
    rows_changed = run_change(
        "UPDATE users SET "
        "  locked_until  = IF(failed_logins + 1 >= %s, NOW() + INTERVAL %s MINUTE, locked_until), "
        "  failed_logins = IF(failed_logins + 1 >= %s, 0, failed_logins + 1) "
        "WHERE id = %s AND (locked_until IS NULL OR locked_until <= NOW())",
        (MAX_FAILED_LOGINS, LOCK_MINUTES, MAX_FAILED_LOGINS, user_id),
    )
    # 1 row changed = the account was not locked, so this attempt may continue
    return rows_changed == 1


def is_locked_now(user_id):
    """True if the account is locked at this moment (checked with MySQL's own clock)."""
    row = fetch_one(
        "SELECT (locked_until IS NOT NULL AND locked_until > NOW()) AS locked "
        "FROM users WHERE id = %s",
        (user_id,),
    )
    return bool(row and row["locked"])


def reset_failed_logins(user_id):
    """After a correct login, clear the attempt counter and any lock. B10"""
    run_change(
        "UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = %s",
        (user_id,),
    )


def go_to_dashboard():
    """Send the logged-in user to the right dashboard for their role."""
    if session.get("role") == "admin":
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("student.dashboard"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Show the registration form (GET) or create a new student account (POST)."""
    if "user_id" in session:
        return go_to_dashboard()

    if request.method == "GET":
        return render_template("auth/register.html")

    # 1. Read the form values and clean them up
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    # 2. Validate on the server (never trust browser-side checks alone)
    errors = []
    if not full_name or not email or not password or not confirm_password:
        errors.append("All fields are required.")
    if len(full_name) > 100:
        errors.append("Full name must be 100 characters or fewer.")
    if email and (len(email) > 255 or not EMAIL_PATTERN.match(email)):
        errors.append("Please enter a valid email address.")
    if password and len(password) < MIN_PASSWORD_LENGTH:
        errors.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if password != confirm_password:
        errors.append("Passwords do not match.")

    if errors:
        for error in errors:
            flash(error, "danger")
        # Send back what they typed (except passwords) so they don't retype it
        return render_template("auth/register.html", full_name=full_name, email=email)

    try:
        # 3. Make sure the email is not already registered
        if get_user_by_email(email):
            flash("An account with this email already exists.", "danger")
            return render_template("auth/register.html", full_name=full_name, email=email)

        # 4. Hash the password and save the new student
        password_hash = generate_password_hash(password)
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (full_name, email, password_hash, role) "
                    "VALUES (%s, %s, %s, 'student')",
                    (full_name, email, password_hash),
                )
            connection.commit()
        finally:
            connection.close()

    except pymysql.MySQLError:
        flash("Something went wrong with the database. Please try again later.", "danger")
        return render_template("auth/register.html", full_name=full_name, email=email)

    flash("Registration successful. Please log in.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form (GET) or check the email and password (POST)."""
    if "user_id" in session:
        return go_to_dashboard()

    if request.method == "GET":
        return render_template("auth/login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        flash("Please enter your email and password.", "danger")
        return render_template("auth/login.html", email=email)

    try:
        user = get_user_by_email(email)

        # Unknown email: same message as a wrong password,
        # so attackers cannot find out which emails are registered
        if user is None:
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", email=email)

        # N3: count this attempt FIRST. If the account is locked, the password
        # is never checked, so guessing (even in parallel) is useless.
        if not register_login_attempt(user["id"]):
            flash(LOCKED_MESSAGE, "danger")
            return render_template("auth/login.html", email=email)

        if not check_password_hash(user["password_hash"], password):
            # This wrong attempt may have been the one that locked the account
            if is_locked_now(user["id"]):
                flash(LOCKED_MESSAGE, "danger")
            else:
                flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", email=email)

        if not user["is_active"]:
            flash("Your account has been deactivated. Please contact the admin.", "danger")
            return render_template("auth/login.html", email=email)

        # Correct password: start counting from 0 again
        reset_failed_logins(user["id"])

    except pymysql.MySQLError:
        flash("Something went wrong with the database. Please try again later.", "danger")
        return render_template("auth/login.html", email=email)

    # Start a fresh session, then remember who is logged in
    session.clear()
    session["user_id"] = user["id"]
    session["full_name"] = user["full_name"]
    session["role"] = user["role"]

    flash(f"Welcome back, {user['full_name']}!", "success")
    return go_to_dashboard()


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Forget the logged-in user and go back to the home page.
    POST only (with a CSRF token), so other websites cannot log users out."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))