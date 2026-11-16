"""
routes/student.py
Student pages: dashboard, subjects, and bookmarks.
These routes are grouped in a Flask Blueprint called "student".
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from db import get_connection
from utils.auth_helpers import login_required

student_bp = Blueprint("student", __name__)


# ------------------------------------------------------------------
# Small database helpers (open connection -> run query -> close)
# ------------------------------------------------------------------
def fetch_all(sql, params=()):
    """Run a SELECT query and return all rows as a list of dictionaries."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    finally:
        connection.close()


def fetch_one(sql, params=()):
    """Run a SELECT query and return the first row (or None)."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()
    finally:
        connection.close()


def run_change(sql, params=()):
    """Run an INSERT, UPDATE or DELETE query and save the change."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
        connection.commit()
    finally:
        connection.close()


# The columns we show for a material. The LEFT JOIN on bookmarks tells us
# whether the logged-in student has bookmarked it (is_bookmarked = 1 or 0).
MATERIAL_COLUMNS = """
    SELECT m.id, m.title, m.description, m.uploaded_at,
           s.id AS subject_id, s.name AS subject_name,
           u.full_name AS uploader_name,
           (b.user_id IS NOT NULL) AS is_bookmarked
    FROM materials m
    JOIN subjects s ON s.id = m.subject_id
    JOIN users u    ON u.id = m.user_id
    LEFT JOIN bookmarks b ON b.material_id = m.id AND b.user_id = %s
"""

# Subjects with the number of APPROVED materials in each
SUBJECTS_WITH_COUNTS = """
    SELECT s.id, s.name, s.description, COUNT(m.id) AS material_count
    FROM subjects s
    LEFT JOIN materials m ON m.subject_id = s.id AND m.status = 'approved'
    GROUP BY s.id, s.name, s.description
    ORDER BY s.name
"""


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------
@student_bp.route("/dashboard")
@login_required
def dashboard():
    """Student dashboard: subjects, recent materials, bookmarks, progress."""
    # Admins have their own dashboard, so send them there instead
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    user_id = session["user_id"]

    subjects = fetch_all(SUBJECTS_WITH_COUNTS)

    recent_materials = fetch_all(
        MATERIAL_COLUMNS + " WHERE m.status = 'approved' ORDER BY m.uploaded_at DESC, m.id DESC LIMIT 5",
        (user_id,),
    )

    bookmarked_materials = fetch_all(
        MATERIAL_COLUMNS
        + " WHERE b.user_id IS NOT NULL AND m.status = 'approved'"
        + " ORDER BY b.created_at DESC LIMIT 5",
        (user_id,),
    )

    # Quiz progress: quiz_attempts has no user_id, so we find the student
    # through quizzes.user_id (quizzes are private to their owner)
    progress = fetch_one(
        "SELECT COUNT(qa.id) AS quizzes_taken, "
        "       AVG(qa.score * 100.0 / qa.total_questions) AS average_percent "
        "FROM quiz_attempts qa "
        "JOIN quizzes q ON q.id = qa.quiz_id "
        "WHERE q.user_id = %s",
        (user_id,),
    )

    return render_template(
        "dashboard.html",
        subjects=subjects,
        recent_materials=recent_materials,
        bookmarked_materials=bookmarked_materials,
        progress=progress,
    )


# ------------------------------------------------------------------
# Subjects
# ------------------------------------------------------------------
@student_bp.route("/subjects")
@login_required
def subjects():
    """List every subject with its number of approved materials."""
    all_subjects = fetch_all(SUBJECTS_WITH_COUNTS)
    return render_template("subjects/list.html", subjects=all_subjects)


@student_bp.route("/subjects/<int:subject_id>")
@login_required
def subject_detail(subject_id):
    """Show one subject and its approved materials."""
    subject = fetch_one(
        "SELECT id, name, description FROM subjects WHERE id = %s",
        (subject_id,),
    )
    if subject is None:
        abort(404)  # no such subject -> "Not Found" page

    materials = fetch_all(
        MATERIAL_COLUMNS
        + " WHERE m.subject_id = %s AND m.status = 'approved' ORDER BY m.uploaded_at DESC, m.id DESC",
        (session["user_id"], subject_id),
    )
    return render_template("subjects/detail.html", subject=subject, materials=materials)


# ------------------------------------------------------------------
# Bookmarks
# ------------------------------------------------------------------
@student_bp.route("/bookmarks")
@login_required
def bookmarks():
    """Show all materials the logged-in student has bookmarked."""
    bookmarked_materials = fetch_all(
        MATERIAL_COLUMNS
        + " WHERE b.user_id IS NOT NULL AND m.status = 'approved' ORDER BY b.created_at DESC",
        (session["user_id"],),
    )
    return render_template("bookmarks.html", materials=bookmarked_materials)


def go_back():
    """Return to the page the student came from (only pages on our own site)."""
    next_page = request.form.get("next", "")
    # Only allow paths like "/subjects/2", never full links to other websites
    if next_page.startswith("/") and not next_page.startswith("//"):
        return redirect(next_page)
    return redirect(url_for("student.dashboard"))


@student_bp.route("/bookmarks/<int:material_id>/add", methods=["POST"])
@login_required
def add_bookmark(material_id):
    """Bookmark an approved material for the logged-in student."""
    user_id = session["user_id"]  # always from the session, never from the form

    material = fetch_one(
        "SELECT id FROM materials WHERE id = %s AND status = 'approved'",
        (material_id,),
    )
    if material is None:
        flash("That material is not available.", "danger")
        return go_back()

    already_saved = fetch_one(
        "SELECT user_id FROM bookmarks WHERE user_id = %s AND material_id = %s",
        (user_id, material_id),
    )
    if already_saved is None:
        run_change(
            "INSERT INTO bookmarks (user_id, material_id) VALUES (%s, %s)",
            (user_id, material_id),
        )

    flash("Material bookmarked.", "success")
    return go_back()


@student_bp.route("/bookmarks/<int:material_id>/remove", methods=["POST"])
@login_required
def remove_bookmark(material_id):
    """Remove one of the logged-in student's bookmarks."""
    run_change(
        "DELETE FROM bookmarks WHERE user_id = %s AND material_id = %s",
        (session["user_id"], material_id),
    )
    flash("Bookmark removed.", "info")
    return go_back()