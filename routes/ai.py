"""
routes/ai.py
AI features for study materials: summaries and quizzes.
All AI work happens in services/ai_service.py; these routes only check
permissions, call the services, save results, and show pages.
"""
import os

import pymysql
from flask import Blueprint, abort, current_app, flash, redirect, render_template, session, url_for

from db import fetch_all, fetch_one, get_connection, run_change
from routes.materials import can_delete, get_viewable_material_or_404
from services.ai_service import AIServiceError, generate_quiz_questions, summarise
from services.pdf_service import PdfTextError, extract_text
from utils.auth_helpers import login_required

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")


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
    return redirect(url_for("ai.view_quiz", quiz_id=quiz_id))


@ai_bp.route("/quizzes")
@login_required
def my_quizzes():
    """All quizzes the current user has generated (quizzes are private)."""
    quizzes = fetch_all(
        "SELECT q.id, q.title, q.created_at, m.id AS material_id, m.title AS material_title, "
        "       (SELECT COUNT(*) FROM quiz_questions qq WHERE qq.quiz_id = q.id) AS question_count "
        "FROM quizzes q "
        "JOIN materials m ON m.id = q.material_id "
        "WHERE q.user_id = %s "
        "ORDER BY q.created_at DESC, q.id DESC",
        (session["user_id"],),
    )
    return render_template("quizzes/mine.html", quizzes=quizzes)


@ai_bp.route("/quizzes/<int:quiz_id>")
@login_required
def view_quiz(quiz_id):
    """Show one of the current user's quizzes (preview with answers until Phase 9)."""
    # "AND q.user_id = %s" makes sure nobody can open someone else's quiz
    quiz = fetch_one(
        "SELECT q.id, q.title, q.created_at, m.id AS material_id, m.title AS material_title "
        "FROM quizzes q JOIN materials m ON m.id = q.material_id "
        "WHERE q.id = %s AND q.user_id = %s",
        (quiz_id, session["user_id"]),
    )
    if quiz is None:
        abort(404)

    questions = fetch_all(
        "SELECT id, question_text, option_a, option_b, option_c, option_d, correct_option "
        "FROM quiz_questions WHERE quiz_id = %s ORDER BY id",
        (quiz_id,),
    )
    return render_template("quizzes/view.html", quiz=quiz, questions=questions)