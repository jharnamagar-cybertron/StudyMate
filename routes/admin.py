"""
routes/admin.py
Admin pages: dashboard, material approval, user list, and subject management.
These routes are grouped in a Flask Blueprint called "admin" (all URLs start with /admin).
Every route is protected by @admin_required.
"""
import pymysql
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from db import fetch_all, fetch_one, run_change
from utils.auth_helpers import admin_required
from utils.calendar_helpers import build_month, parse_month
from utils.url_helpers import redirect_back

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

MATERIAL_STATUSES = ["pending", "approved", "rejected"]
MAX_SUBJECT_NAME_LENGTH = 100
MAX_SUBJECT_DESCRIPTION_LENGTH = 1000


def go_back(default_endpoint):
    """Return to the page the admin came from (only pages on our own site). B6"""
    return redirect_back(default_endpoint)


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------
@admin_bp.route("/")
@admin_required
def dashboard():
    """Overview: counts, insights, calendar and the oldest materials waiting for approval."""
    counts = fetch_one(
        "SELECT "
        " (SELECT COUNT(*) FROM users WHERE role = 'student') AS students, "
        " (SELECT COUNT(*) FROM materials) AS materials, "
        " (SELECT COUNT(*) FROM materials WHERE status = 'pending') AS pending, "
        " (SELECT COUNT(*) FROM subjects) AS subjects"
    )

    pending_materials = fetch_all(
        "SELECT m.id, m.title, m.uploaded_at, s.name AS subject_name, u.full_name AS uploader_name "
        "FROM materials m "
        "JOIN subjects s ON s.id = m.subject_id "
        "JOIN users u    ON u.id = m.user_id "
        "WHERE m.status = 'pending' "
        "ORDER BY m.uploaded_at ASC, m.id ASC "  # oldest first: they have waited longest
        "LIMIT 5"
    )

    # ---------------- Insights (all read-only) ----------------

    # 1. Approved materials in each subject (subjects with none still appear, with 0)
    subject_counts = fetch_all(
        "SELECT s.id, s.name, COUNT(m.id) AS approved_count "
        "FROM subjects s "
        "LEFT JOIN materials m ON m.subject_id = s.id AND m.status = 'approved' "
        "GROUP BY s.id, s.name "
        "ORDER BY approved_count DESC, s.name"
    )

    # 2. How many materials have each status. Start every status at 0,
    #    because GROUP BY only returns statuses that actually exist.
    status_counts = {status: 0 for status in MATERIAL_STATUSES}
    for row in fetch_all("SELECT status, COUNT(*) AS total FROM materials GROUP BY status"):
        status_counts[row["status"]] = row["total"]

    # 3. Is the AI part being used?
    activity = fetch_one(
        "SELECT "
        " (SELECT COUNT(*) FROM quizzes) AS quizzes, "
        " (SELECT COUNT(*) FROM quiz_attempts) AS attempts, "
        " (SELECT AVG(score * 100.0 / total_questions) FROM quiz_attempts) AS average_percent, "
        " (SELECT COUNT(*) FROM materials WHERE summary IS NOT NULL) AS summaries"
    )

    # 4. The 5 newest events: student registrations and uploads, mixed together.
    #    UNION ALL joins the two result lists; ORDER BY then sorts the combined list.
    recent_activity = fetch_all(
        "SELECT 'registered' AS kind, full_name AS person, NULL AS title, created_at AS happened_at "
        "FROM users WHERE role = 'student' "
        "UNION ALL "
        "SELECT 'uploaded' AS kind, u.full_name AS person, m.title AS title, m.uploaded_at AS happened_at "
        "FROM materials m JOIN users u ON u.id = m.user_id "
        "ORDER BY happened_at DESC "
        "LIMIT 5"
    )

    # 5. UI redesign Step 4: calendar with a dot on every day a material was uploaded
    #    (any status, so the admin also sees days with new pending uploads).
    #    Same helper as the student dashboard (utils/calendar_helpers.py).
    today = fetch_one("SELECT CURDATE() AS today")["today"]
    year, month = parse_month(request.args.get("month"), today)
    upload_days = fetch_all(
        "SELECT DISTINCT DAY(uploaded_at) AS day FROM materials "
        "WHERE YEAR(uploaded_at) = %s AND MONTH(uploaded_at) = %s",
        (year, month),
    )
    calendar_month = build_month(year, month, {row["day"] for row in upload_days}, today)

    return render_template(
        "admin/dashboard.html",
        counts=counts,
        pending_materials=pending_materials,
        subject_counts=subject_counts,
        status_counts=status_counts,
        activity=activity,
        recent_activity=recent_activity,
        calendar_month=calendar_month,
    )


# ------------------------------------------------------------------
# Material management
# ------------------------------------------------------------------
@admin_bp.route("/materials")
@admin_required
def materials():
    """All materials, filtered by status with tabs (pending is the default)."""
    status = request.args.get("status", "pending")
    if status not in MATERIAL_STATUSES + ["all"]:
        status = "pending"

    sql = (
        "SELECT m.id, m.title, m.status, m.uploaded_at, "
        "       s.name AS subject_name, u.full_name AS uploader_name "
        "FROM materials m "
        "JOIN subjects s ON s.id = m.subject_id "
        "JOIN users u    ON u.id = m.user_id "
    )
    params = ()
    if status != "all":
        sql += "WHERE m.status = %s "
        params = (status,)
    sql += "ORDER BY m.uploaded_at DESC, m.id DESC"

    material_list = fetch_all(sql, params)

    # Numbers shown on the tabs, e.g. "Pending (3)"
    status_counts = {row["status"]: row["total"] for row in fetch_all(
        "SELECT status, COUNT(*) AS total FROM materials GROUP BY status"
    )}
    status_counts["all"] = sum(status_counts.values())

    return render_template(
        "admin/materials.html",
        materials=material_list,
        current_status=status,
        status_counts=status_counts,
    )


def set_material_status(material_id, new_status):
    """Change a material's status (approve or reject)."""
    material = fetch_one("SELECT id, title FROM materials WHERE id = %s", (material_id,))
    if material is None:
        abort(404)
    run_change("UPDATE materials SET status = %s WHERE id = %s", (new_status, material_id))
    return material


@admin_bp.route("/materials/<int:material_id>/approve", methods=["POST"])
@admin_required
def approve_material(material_id):
    material = set_material_status(material_id, "approved")
    flash(f"\"{material['title']}\" approved. It is now visible to all students.", "success")
    return go_back("admin.materials")


@admin_bp.route("/materials/<int:material_id>/reject", methods=["POST"])
@admin_required
def reject_material(material_id):
    material = set_material_status(material_id, "rejected")
    flash(f"\"{material['title']}\" rejected.", "info")
    return go_back("admin.materials")


# ------------------------------------------------------------------
# Users (read-only list)
# ------------------------------------------------------------------
@admin_bp.route("/users")
@admin_required
def users():
    """All users with their role, status (active/inactive) and number of uploads."""
    user_list = fetch_all(
        "SELECT u.id, u.full_name, u.email, u.role, u.is_active, u.created_at, "
        "       COUNT(m.id) AS upload_count "
        "FROM users u "
        "LEFT JOIN materials m ON m.user_id = u.id "
        "GROUP BY u.id, u.full_name, u.email, u.role, u.is_active, u.created_at "
        "ORDER BY u.role, u.full_name"
    )
    return render_template("admin/users.html", users=user_list)


# ------------------------------------------------------------------
# Subject management
# ------------------------------------------------------------------
@admin_bp.route("/subjects")
@admin_required
def subjects():
    """All subjects with how many materials (any status) each one has."""
    subject_list = fetch_all(
        "SELECT s.id, s.name, s.description, COUNT(m.id) AS material_count "
        "FROM subjects s "
        "LEFT JOIN materials m ON m.subject_id = s.id "
        "GROUP BY s.id, s.name, s.description "
        "ORDER BY s.name"
    )
    return render_template("admin/subjects.html", subjects=subject_list)


def validate_subject_form(name, description, subject_id=None):
    """Return a list of error messages for the subject form (empty list = valid)."""
    errors = []
    if not name:
        errors.append("Please enter a subject name.")
    elif len(name) > MAX_SUBJECT_NAME_LENGTH:
        errors.append(f"Subject name must be {MAX_SUBJECT_NAME_LENGTH} characters or fewer.")
    else:
        # Subject names must be unique (another subject, not this one when editing)
        existing = fetch_one(
            "SELECT id FROM subjects WHERE name = %s AND id != %s",
            (name, subject_id or 0),
        )
        if existing:
            errors.append("A subject with this name already exists.")

    if len(description) > MAX_SUBJECT_DESCRIPTION_LENGTH:
        errors.append(f"Description must be {MAX_SUBJECT_DESCRIPTION_LENGTH} characters or fewer.")
    return errors


@admin_bp.route("/subjects/new", methods=["GET", "POST"])
@admin_required
def add_subject():
    """Show the empty subject form (GET) or create a subject (POST)."""
    if request.method == "GET":
        return render_template("admin/subject_form.html", subject=None, form={})

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    errors = validate_subject_form(name, description)
    if errors:
        for error in errors:
            flash(error, "danger")
        return render_template("admin/subject_form.html", subject=None,
                               form={"name": name, "description": description})

    run_change(
        "INSERT INTO subjects (name, description) VALUES (%s, %s)",
        (name, description or None),
    )
    flash(f"Subject \"{name}\" added.", "success")
    return redirect(url_for("admin.subjects"))


@admin_bp.route("/subjects/<int:subject_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_subject(subject_id):
    """Show the filled-in subject form (GET) or save changes (POST)."""
    subject = fetch_one("SELECT id, name, description FROM subjects WHERE id = %s", (subject_id,))
    if subject is None:
        abort(404)

    if request.method == "GET":
        form = {"name": subject["name"], "description": subject["description"] or ""}
        return render_template("admin/subject_form.html", subject=subject, form=form)

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    errors = validate_subject_form(name, description, subject_id)
    if errors:
        for error in errors:
            flash(error, "danger")
        return render_template("admin/subject_form.html", subject=subject,
                               form={"name": name, "description": description})

    run_change(
        "UPDATE subjects SET name = %s, description = %s WHERE id = %s",
        (name, description or None, subject_id),
    )
    flash(f"Subject \"{name}\" updated.", "success")
    return redirect(url_for("admin.subjects"))


@admin_bp.route("/subjects/<int:subject_id>/delete", methods=["POST"])
@admin_required
def delete_subject(subject_id):
    """Delete a subject, but only if it has no materials."""
    subject = fetch_one(
        "SELECT s.id, s.name, COUNT(m.id) AS material_count "
        "FROM subjects s LEFT JOIN materials m ON m.subject_id = s.id "
        "WHERE s.id = %s GROUP BY s.id, s.name",
        (subject_id,),
    )
    if subject is None:
        abort(404)

    if subject["material_count"] > 0:
        flash(f"\"{subject['name']}\" still has materials. Delete them first.", "danger")
        return redirect(url_for("admin.subjects"))

    try:
        run_change("DELETE FROM subjects WHERE id = %s", (subject_id,))
    except pymysql.MySQLError:
        # Safety net: the database's ON DELETE RESTRICT also blocks this
        flash("This subject could not be deleted because it is still in use.", "danger")
        return redirect(url_for("admin.subjects"))

    flash(f"Subject \"{subject['name']}\" deleted.", "info")
    return redirect(url_for("admin.subjects"))
