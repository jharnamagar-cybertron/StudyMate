"""
routes/ai.py
AI features for study materials: summaries, quiz generation and Ask My Notes.
All AI work happens in services/ai_service.py; these routes only check
permissions, call the services, save results, and show pages.
(Taking quizzes is in routes/quizzes.py.)

Before calling the AI, every route checks (review issue #1, B4):
  1. the material is approved (admins may use AI on any material)
  2. the PDF can be read (if not, nothing is counted)
  3. the student has not used up today's AI requests (DAILY_AI_LIMIT)
Only then is the request counted and sent to the AI.

Phase 11, Step 2: the PDF itself (first 30 pages) is sent to the AI, not just its text.
Phase 11: students can also create their OWN private summary (personal_summaries table).
"""
import os

import pymysql
from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, session, url_for)

from db import get_connection, run_change
from routes.materials import can_delete, get_personal_summary, get_viewable_material_or_404
from services.ai_service import AIServiceError, answer_question, generate_quiz_questions, summarise
from services.pdf_service import PdfTextError, prepare_for_ai
from utils.ai_limits import DAILY_AI_LIMIT, ai_limit_reached, is_admin, record_ai_request
from utils.auth_helpers import login_required

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")

MAX_QUESTION_LENGTH = 500

NOT_APPROVED_MESSAGE = "AI tools are only available after this material has been approved."
LIMIT_REACHED_MESSAGE = (
    f"You've reached today's limit of {DAILY_AI_LIMIT} AI requests. Please try again tomorrow."
)


def get_material_for_ai(material):
    """Prepare a material's PDF for the AI (raises PdfTextError if it can't be read)."""
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], material["stored_filename"])
    return prepare_for_ai(file_path)


def ai_allowed_on(material):
    """AI may only be used on approved materials (admins may use it on any material)."""
    return material["status"] == "approved" or is_admin()


# ------------------------------------------------------------------
# AI summary (shared: saved in materials.summary, seen by everyone)
# ------------------------------------------------------------------
@ai_bp.route("/materials/<int:material_id>/summary", methods=["POST"])
@login_required
def generate_summary(material_id):
    """Create (or recreate) the shared AI summary of a material and save it."""
    material = get_viewable_material_or_404(material_id)
    detail_page = url_for("materials.detail", material_id=material_id) + "#summary"

    # 1. Only approved materials
    if not ai_allowed_on(material):
        flash(NOT_APPROVED_MESSAGE, "warning")
        return redirect(detail_page)

    # Anyone who can see the material may create the first summary.
    # Replacing an existing summary is only for the uploader or an admin.
    if material["summary"] and not can_delete(material):
        flash("This material already has a summary.", "info")
        return redirect(detail_page)

    # 2. Read the PDF (not counted if it fails)
    try:
        ai_material = get_material_for_ai(material)
    except PdfTextError as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    # 3. Daily limit
    if ai_limit_reached(session["user_id"]):
        flash(LIMIT_REACHED_MESSAGE, "warning")
        return redirect(detail_page)

    # 4. Count the request, then call the AI
    record_ai_request(session["user_id"])
    try:
        summary = summarise(ai_material)
    except AIServiceError as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    run_change("UPDATE materials SET summary = %s WHERE id = %s", (summary, material_id))
    flash("AI summary created.", "success")
    return redirect(detail_page)


# ------------------------------------------------------------------
# Personal summary (private: saved in personal_summaries, seen only by its owner)
# ------------------------------------------------------------------
@ai_bp.route("/materials/<int:material_id>/my-summary", methods=["POST"])
@login_required
def generate_my_summary(material_id):
    """Create or regenerate the logged-in student's OWN summary. The shared summary is not changed."""
    material = get_viewable_material_or_404(material_id)
    detail_page = url_for("materials.detail", material_id=material_id) + "#summary"

    # 1. Only approved materials
    if not ai_allowed_on(material):
        flash(NOT_APPROVED_MESSAGE, "warning")
        return redirect(detail_page)

    # 2. Read the PDF (not counted if it fails)
    try:
        ai_material = get_material_for_ai(material)
    except PdfTextError as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    # 3. Daily limit
    if ai_limit_reached(session["user_id"]):
        flash(LIMIT_REACHED_MESSAGE, "warning")
        return redirect(detail_page)

    # 4. Count the request, then call the AI
    record_ai_request(session["user_id"])
    try:
        summary = summarise(ai_material)
    except AIServiceError as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    # First time: insert a new row. Later: the row already exists (same primary key
    # user_id + material_id), so replace its summary and time instead.
    run_change(
        "INSERT INTO personal_summaries (user_id, material_id, summary) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE summary = %s, generated_at = CURRENT_TIMESTAMP",
        (session["user_id"], material_id, summary, summary),
    )
    flash("Your own summary is ready. Only you can see it.", "success")
    return redirect(detail_page)


# ------------------------------------------------------------------
# AI quizzes
# ------------------------------------------------------------------
def save_quiz(user_id, material_id, title, questions):
    """
    Save a quiz and all its questions in ONE transaction:
    either everything is saved, or nothing is (no half-saved quizzes).
    Returns the new quiz's id.
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO quizzes (user_id, material_id, title) VALUES (%s, %s, %s)",
                (user_id, material_id, title),
            )
            quiz_id = cursor.lastrowid  # the id MySQL just gave the new quiz

            for question in questions:
                cursor.execute(
                    "INSERT INTO quiz_questions "
                    "(quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (
                        quiz_id,
                        question["question_text"],
                        question["option_a"],
                        question["option_b"],
                        question["option_c"],
                        question["option_d"],
                        question["correct_option"],
                    ),
                )
        connection.commit()  # save everything at once
        return quiz_id
    except Exception:
        connection.rollback()  # undo everything if any step failed
        raise
    finally:
        connection.close()


@ai_bp.route("/materials/<int:material_id>/quiz", methods=["POST"])
@login_required
def generate_quiz(material_id):
    """Create a new AI quiz from a material. The quiz belongs only to the current user."""
    material = get_viewable_material_or_404(material_id)
    detail_page = url_for("materials.detail", material_id=material_id) + "#quiz"

    # 1. Only approved materials
    if not ai_allowed_on(material):
        flash(NOT_APPROVED_MESSAGE, "warning")
        return redirect(detail_page)

    # 2. Read the PDF (not counted if it fails)
    try:
        ai_material = get_material_for_ai(material)
    except PdfTextError as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    # 3. Daily limit
    if ai_limit_reached(session["user_id"]):
        flash(LIMIT_REACHED_MESSAGE, "warning")
        return redirect(detail_page)

    # 4. Count the request, then call the AI
    record_ai_request(session["user_id"])
    try:
        questions = generate_quiz_questions(ai_material)
    except AIServiceError as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    title = ("Quiz: " + material["title"])[:200]
    try:
        quiz_id = save_quiz(session["user_id"], material_id, title, questions)
    except pymysql.MySQLError:
        flash("The quiz could not be saved because of a database problem. Please try again.", "danger")
        return redirect(detail_page)

    flash(f"Quiz created with {len(questions)} questions.", "success")
    return redirect(url_for("quizzes.take_quiz", quiz_id=quiz_id))


# ------------------------------------------------------------------
# Ask My Notes
# ------------------------------------------------------------------
@ai_bp.route("/materials/<int:material_id>/ask", methods=["POST"])
@login_required
def ask_notes(material_id):
    """Answer a question about one material, using that material as the main source."""
    material = get_viewable_material_or_404(material_id)
    ask_section = url_for("materials.detail", material_id=material_id) + "#ask"

    # 1. Only approved materials
    if not ai_allowed_on(material):
        flash(NOT_APPROVED_MESSAGE, "warning")
        return redirect(ask_section)

    question = request.form.get("question", "").strip()
    if not question:
        flash("Please type a question.", "danger")
        return redirect(ask_section)
    if len(question) > MAX_QUESTION_LENGTH:
        flash(f"Your question must be {MAX_QUESTION_LENGTH} characters or fewer.", "danger")
        return redirect(ask_section)

    # 2. Read the PDF (not counted if it fails)
    try:
        ai_material = get_material_for_ai(material)
    except PdfTextError as error:
        flash(str(error), "danger")
        return redirect(ask_section)

    # 3. Daily limit
    if ai_limit_reached(session["user_id"]):
        flash(LIMIT_REACHED_MESSAGE, "warning")
        return redirect(ask_section)

    # 4. Count the request, then call the AI
    record_ai_request(session["user_id"])
    try:
        answer = answer_question(ai_material, question)
    except AIServiceError as error:
        flash(str(error), "danger")
        return redirect(ask_section)

    # Show the material page again, with the question and answer.
    # The answer is not saved in the database.
    return render_template(
        "materials/detail.html",
        material=material,
        can_delete=can_delete(material),
        personal_summary=get_personal_summary(material_id),  # keeps the summary card correct
        asked_question=question,
        ai_answer=answer,
    )