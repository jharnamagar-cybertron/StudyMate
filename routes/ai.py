"""
routes/ai.py
AI features for study materials: summaries, quiz generation and Ask My Notes.
All AI work happens in services/ai_service.py; these routes only check
permissions, call the services, save results, and show pages.
(Taking quizzes is in routes/quizzes.py.)
"""
import os

import pymysql
from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, session, url_for)

from db import get_connection, run_change
from routes.materials import can_delete, get_viewable_material_or_404
from services.ai_service import AIServiceError, answer_question, generate_quiz_questions, summarise
from services.pdf_service import PdfTextError, extract_text
from utils.auth_helpers import login_required

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")

MAX_QUESTION_LENGTH = 500


def get_material_text(material):
    """Read the text of a material's PDF (raises PdfTextError if it can't)."""
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], material["stored_filename"])
    return extract_text(file_path)


# ------------------------------------------------------------------
# AI summary
# ------------------------------------------------------------------
@ai_bp.route("/materials/<int:material_id>/summary", methods=["POST"])
@login_required
def generate_summary(material_id):
    """Create (or recreate) the AI summary of a material and save it."""
    material = get_viewable_material_or_404(material_id)
    detail_page = url_for("materials.detail", material_id=material_id) + "#summary"

    # Anyone who can see the material may create the first summary.
    # Replacing an existing summary is only for the uploader or an admin.
    if material["summary"] and not can_delete(material):
        flash("This material already has a summary.", "info")
        return redirect(detail_page)

    try:
        text = get_material_text(material)
        summary = summarise(text)
    except (PdfTextError, AIServiceError) as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    run_change("UPDATE materials SET summary = %s WHERE id = %s", (summary, material_id))
    flash("AI summary created.", "success")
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

    try:
        text = get_material_text(material)
        questions = generate_quiz_questions(text)
    except (PdfTextError, AIServiceError) as error:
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
    """Answer a question about one material, using only that material's text."""
    material = get_viewable_material_or_404(material_id)
    ask_section = url_for("materials.detail", material_id=material_id) + "#ask"

    question = request.form.get("question", "").strip()
    if not question:
        flash("Please type a question.", "danger")
        return redirect(ask_section)
    if len(question) > MAX_QUESTION_LENGTH:
        flash(f"Your question must be {MAX_QUESTION_LENGTH} characters or fewer.", "danger")
        return redirect(ask_section)

    try:
        text = get_material_text(material)
        answer = answer_question(text, question)
    except (PdfTextError, AIServiceError) as error:
        flash(str(error), "danger")
        return redirect(ask_section)

    # Show the material page again, with the question and answer.
    # The answer is not saved in the database.
    return render_template(
        "materials/detail.html",
        material=material,
        can_delete=can_delete(material),
        asked_question=question,
        ai_answer=answer,
    )