"""
routes/student.py
Student pages: dashboard, subjects, and bookmarks.
These routes are grouped in a Flask Blueprint called "student".
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from db import fetch_all, fetch_one, run_change
from utils.auth_helpers import login_required
from utils.calendar_helpers import build_month, parse_month
from utils.url_helpers import redirect_back

student_bp = Blueprint("student", __name__)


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
    """Student dashboard: subjects, recent materials, bookmarks, progress, calendar."""
    # Admins have their own dashboard, so send them there instead
    if session.get("role") == "admin":
        return redirect(url_for("admin.dashboard"))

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

    # Quiz progress (number of attempts, average and best percentage).
    # quiz_attempts has no user_id, so we find the student through
    # quizzes.user_id (quizzes are private to their owner)
    progress = fetch_one(
        "SELECT COUNT(qa.id) AS quizzes_taken, "
        "       AVG(qa.score * 100.0 / qa.total_questions) AS average_percent, "
        "       MAX(qa.score * 100.0 / qa.total_questions) AS best_percent "
        "FROM quiz_attempts qa "
        "JOIN quizzes q ON q.id = qa.quiz_id "
        "WHERE q.user_id = %s",
        (user_id,),
    )

    # The student's 5 most recent quiz attempts, with the topic (material title)
    # each quiz came from (quiz -> material).
    # B2: LEFT JOIN, so attempts on quizzes whose material was deleted still
    # show (material_title is then None).
    recent_results = fetch_all(
        "SELECT qa.score, qa.total_questions, qa.attempted_at, q.id AS quiz_id, "
        "       m.title AS material_title "
        "FROM quiz_attempts qa "
        "JOIN quizzes q ON q.id = qa.quiz_id "
        "LEFT JOIN materials m ON m.id = q.material_id "
        "WHERE q.user_id = %s "
        "ORDER BY qa.attempted_at DESC, qa.id DESC "
        "LIMIT 5",
        (user_id,),
    )

    # UI redesign Step 3: calendar with a dot on every day the student took a quiz.
    # MySQL's own date decides "today", the same clock that saved attempted_at.
    today = fetch_one("SELECT CURDATE() AS today")["today"]
    # ?month=2026-11 shows another month; anything invalid shows this month
    year, month = parse_month(request.args.get("month"), today)
    quiz_days = fetch_all(
        "SELECT DISTINCT DAY(qa.attempted_at) AS day "
        "FROM quiz_attempts qa "
        "JOIN quizzes q ON q.id = qa.quiz_id "
        "WHERE q.user_id = %s "
        "  AND YEAR(qa.attempted_at) = %s AND MONTH(qa.attempted_at) = %s",
        (user_id, year, month),
    )
    calendar_month = build_month(year, month, {row["day"] for row in quiz_days}, today)

    return render_template(
        "dashboard.html",
        subjects=subjects,
        recent_materials=recent_materials,
        bookmarked_materials=bookmarked_materials,
        progress=progress,
        recent_results=recent_results,
        calendar_month=calendar_month,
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
    """Return to the page the student came from (only pages on our own site). B6"""
    return redirect_back("student.dashboard")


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

    # B7: INSERT IGNORE skips the row if this bookmark already exists
    # (the primary key is user_id + material_id). Two clicks at the same
    # moment can no longer cause a "duplicate key" error.
    run_change(
        "INSERT IGNORE INTO bookmarks (user_id, material_id) VALUES (%s, %s)",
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
