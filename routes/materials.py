"""
routes/materials.py
Study materials: browse/search, upload, view, download, delete, and "my uploads".
These routes are grouped in a Flask Blueprint called "materials".
"""
import os

import pymysql
from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, send_from_directory, session, url_for)

from db import fetch_all, fetch_one, run_change
from routes.student import MATERIAL_COLUMNS
from utils.auth_helpers import login_required
from utils.file_helpers import (clean_original_filename, has_pdf_extension,
                                looks_like_pdf, make_stored_filename)
from utils.url_helpers import safe_next_url

materials_bp = Blueprint("materials", __name__, url_prefix="/materials")

MAX_TITLE_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 2000


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def get_material(material_id):
    """Return one material with its subject, uploader and bookmark status, or None."""
    return fetch_one(
        "SELECT m.id, m.user_id, m.title, m.description, m.original_filename, "
        "       m.stored_filename, m.status, m.summary, m.uploaded_at, "
        "       s.id AS subject_id, s.name AS subject_name, "
        "       u.full_name AS uploader_name, "
        "       (b.user_id IS NOT NULL) AS is_bookmarked "
        "FROM materials m "
        "JOIN subjects s ON s.id = m.subject_id "
        "JOIN users u    ON u.id = m.user_id "
        "LEFT JOIN bookmarks b ON b.material_id = m.id AND b.user_id = %s "
        "WHERE m.id = %s",
        (session["user_id"], material_id),
    )


def get_personal_summary(material_id):
    """
    The logged-in student's OWN summary of this material, or None. (Phase 11)
    Always filtered by the user id from the session, so students can only
    ever see their own personal summaries.
    """
    return fetch_one(
        "SELECT summary, generated_at FROM personal_summaries "
        "WHERE user_id = %s AND material_id = %s",
        (session["user_id"], material_id),
    )


def is_admin():
    return session.get("role") == "admin"


def can_view(material):
    """Approved materials: everyone. Pending/rejected: only the uploader and admins."""
    return (
        material["status"] == "approved"
        or material["user_id"] == session["user_id"]
        or is_admin()
    )


def can_delete(material):
    """Only the uploader and admins can delete a material."""
    return material["user_id"] == session["user_id"] or is_admin()


def get_viewable_material_or_404(material_id):
    """Load a material, or show 'Not Found' if it doesn't exist or the user may not see it."""
    material = get_material(material_id)
    # We answer 404 (not 403) for hidden materials, so nobody can tell they exist
    if material is None or not can_view(material):
        abort(404)
    return material


def get_all_subjects():
    return fetch_all("SELECT id, name FROM subjects ORDER BY name")


def escape_like(text):
    """
    Make search text safe for SQL LIKE. (Review issue #1, B9)
    In LIKE, % means "anything" and _ means "any one character", so a search
    for "%" would match every material. Putting a backslash in front makes
    MySQL treat them as normal characters. The backslash itself is escaped first.
    """
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ------------------------------------------------------------------
# Browse and search
# ------------------------------------------------------------------
@materials_bp.route("/")
@login_required
def list_materials():
    """All approved materials, with optional search text and subject filter."""
    search_text = request.args.get("q", "").strip()[:100]
    subject_id = request.args.get("subject", type=int)  # None if missing or not a number

    conditions = ["m.status = 'approved'"]
    params = [session["user_id"]]  # for the bookmarks LEFT JOIN in MATERIAL_COLUMNS

    if search_text:
        conditions.append("(m.title LIKE %s OR m.description LIKE %s)")
        # B9: escape %, _ and \ so they are searched for as normal characters
        pattern = "%" + escape_like(search_text) + "%"
        params += [pattern, pattern]

    if subject_id:
        conditions.append("m.subject_id = %s")
        params.append(subject_id)

    sql = (
        MATERIAL_COLUMNS
        + " WHERE " + " AND ".join(conditions)
        + " ORDER BY m.uploaded_at DESC, m.id DESC"
    )
    materials = fetch_all(sql, tuple(params))

    return render_template(
        "materials/list.html",
        materials=materials,
        subjects=get_all_subjects(),
        search_text=search_text,
        selected_subject_id=subject_id,
    )


# ------------------------------------------------------------------
# Upload
# ------------------------------------------------------------------
@materials_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    """Show the upload form (GET) or save a new PDF material (POST)."""
    subjects = get_all_subjects()

    if request.method == "GET":
        return render_template("materials/upload.html", subjects=subjects, form={})

    # 1. Read the form
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    subject_id = request.form.get("subject_id", type=int)
    uploaded_file = request.files.get("file")

    # 2. Validate everything before saving anything
    errors = []
    if not title:
        errors.append("Please enter a title.")
    elif len(title) > MAX_TITLE_LENGTH:
        errors.append(f"Title must be {MAX_TITLE_LENGTH} characters or fewer.")

    if len(description) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"Description must be {MAX_DESCRIPTION_LENGTH} characters or fewer.")

    valid_subject_ids = [subject["id"] for subject in subjects]
    if subject_id not in valid_subject_ids:
        errors.append("Please choose a subject.")

    if uploaded_file is None or uploaded_file.filename == "":
        errors.append("Please choose a PDF file.")
    elif not has_pdf_extension(uploaded_file.filename):
        errors.append("Only PDF files (.pdf) are allowed.")
    elif not looks_like_pdf(uploaded_file):
        errors.append("This file is not a real PDF.")

    if errors:
        for error in errors:
            flash(error, "danger")
        form = {"title": title, "description": description, "subject_id": subject_id}
        return render_template("materials/upload.html", subjects=subjects, form=form)

    # 3. Save the file under a random name in the uploads folder
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)  # create uploads/ the first time
    stored_filename = make_stored_filename()
    file_path = os.path.join(upload_folder, stored_filename)
    uploaded_file.save(file_path)

    # 4. Save the details in the database.
    # Admin uploads are published straight away; student uploads wait for approval.
    status = "approved" if is_admin() else "pending"
    try:
        run_change(
            "INSERT INTO materials "
            "(user_id, subject_id, title, description, original_filename, stored_filename, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                session["user_id"],
                subject_id,
                title,
                description or None,
                clean_original_filename(uploaded_file.filename),
                stored_filename,
                status,
            ),
        )
    except pymysql.MySQLError:
        os.remove(file_path)  # don't leave a file on disk without a database row
        flash("Something went wrong with the database. Please try again.", "danger")
        form = {"title": title, "description": description, "subject_id": subject_id}
        return render_template("materials/upload.html", subjects=subjects, form=form)

    if status == "approved":
        flash("Material uploaded and published.", "success")
    else:
        flash("Material uploaded. It will be visible to other students after admin approval.", "success")
    return redirect(url_for("materials.my_uploads"))


# ------------------------------------------------------------------
# My uploads
# ------------------------------------------------------------------
@materials_bp.route("/mine")
@login_required
def my_uploads():
    """The logged-in user's own uploads, with their approval status."""
    materials = fetch_all(
        "SELECT m.id, m.title, m.status, m.uploaded_at, s.name AS subject_name "
        "FROM materials m "
        "JOIN subjects s ON s.id = m.subject_id "
        "WHERE m.user_id = %s "
        "ORDER BY m.uploaded_at DESC, m.id DESC",
        (session["user_id"],),
    )
    return render_template("materials/mine.html", materials=materials)


# ------------------------------------------------------------------
# View details, view PDF, download
# ------------------------------------------------------------------
@materials_bp.route("/<int:material_id>")
@login_required
def detail(material_id):
    """Show one material's details and actions."""
    material = get_viewable_material_or_404(material_id)
    return render_template(
        "materials/detail.html",
        material=material,
        can_delete=can_delete(material),
        personal_summary=get_personal_summary(material_id),  # Phase 11
    )


@materials_bp.route("/<int:material_id>/view")
@login_required
def view_file(material_id):
    """Open the PDF in the browser."""
    material = get_viewable_material_or_404(material_id)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        material["stored_filename"],
        mimetype="application/pdf",
    )


@materials_bp.route("/<int:material_id>/download")
@login_required
def download_file(material_id):
    """Download the PDF with its original filename."""
    material = get_viewable_material_or_404(material_id)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        material["stored_filename"],
        mimetype="application/pdf",
        as_attachment=True,
        download_name=material["original_filename"],
    )


# ------------------------------------------------------------------
# Delete
# ------------------------------------------------------------------
@materials_bp.route("/<int:material_id>/delete", methods=["POST"])
@login_required
def delete(material_id):
    """Delete a material (database row and file). Only the uploader or an admin."""
    # B8: load it the same way as the view pages. Someone else's pending
    # material gives 404 (as if it doesn't exist), never 403, so nobody can
    # find out that a hidden material exists.
    material = get_viewable_material_or_404(material_id)
    if not can_delete(material):
        abort(403)  # "Forbidden": they can see it (approved) but it isn't theirs

    # Delete the database row first. Its bookmarks and personal summaries are
    # removed automatically (ON DELETE CASCADE). Students' quizzes and scores are
    # KEPT: their material_id becomes NULL (ON DELETE SET NULL). (Review issue #1, B2)
    run_change("DELETE FROM materials WHERE id = %s", (material_id,))

    # Then delete the file from disk (if it is still there)
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], material["stored_filename"])
    if os.path.exists(file_path):
        os.remove(file_path)

    flash(f"\"{material['title']}\" was deleted.", "info")

    # If the form says where to go back to (e.g. the admin materials page), go there.
    # B6: only if it is a safe page on our own site.
    next_page = safe_next_url(request.form.get("next", ""))
    if next_page:
        return redirect(next_page)

    # Otherwise: the uploader goes back to their own list; an admin goes back to all materials
    if material["user_id"] == session["user_id"]:
        return redirect(url_for("materials.my_uploads"))
    return redirect(url_for("materials.list_materials"))