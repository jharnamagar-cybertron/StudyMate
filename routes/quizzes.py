"""
routes/quizzes.py
Taking quizzes: my quizzes list, take a quiz, submit answers, see results.
(Quizzes are CREATED by the AI in routes/ai.py; this file is about TAKING them.)
Quizzes are private: every query checks that the quiz belongs to the logged-in user.

If a quiz's material has been deleted, the quiz and its scores are KEPT and
material_id is NULL. That's why the queries below use LEFT JOIN materials:
a normal JOIN would hide those quizzes. (Review issue #1, B2)
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from db import fetch_all, fetch_one, get_connection
from utils.auth_helpers import login_required

quizzes_bp = Blueprint("quizzes", __name__, url_prefix="/quizzes")

ANSWER_LETTERS = ["A", "B", "C", "D"]


def percent(score, total):
    """Score as a whole-number percentage, e.g. 7 out of 10 -> 70."""
    return round(score * 100 / total) if total else 0


def get_own_quiz_or_404(quiz_id):
    """Load a quiz that belongs to the logged-in user, or show 'Not Found'."""
    # B2: LEFT JOIN, so a quiz whose material was deleted can still be opened.
    # material_id and material_title are then None.
    quiz = fetch_one(
        "SELECT q.id, q.title, q.created_at, m.id AS material_id, m.title AS material_title "
        "FROM quizzes q LEFT JOIN materials m ON m.id = q.material_id "
        "WHERE q.id = %s AND q.user_id = %s",
        (quiz_id, session["user_id"]),
    )
    if quiz is None:
        abort(404)
    return quiz


def get_questions(quiz_id):
    return fetch_all(
        "SELECT id, question_text, option_a, option_b, option_c, option_d, correct_option "
        "FROM quiz_questions WHERE quiz_id = %s ORDER BY id",
        (quiz_id,),
    )


# ------------------------------------------------------------------
# My quizzes
# ------------------------------------------------------------------
@quizzes_bp.route("/")
@login_required
def my_quizzes():
    """All of the user's quizzes, with number of attempts and best score."""
    # B2: LEFT JOIN, so quizzes from deleted materials still appear in the list
    quizzes = fetch_all(
        "SELECT q.id, q.title, q.created_at, m.id AS material_id, m.title AS material_title, "
        "       (SELECT COUNT(*) FROM quiz_questions qq WHERE qq.quiz_id = q.id) AS question_count, "
        "       (SELECT COUNT(*) FROM quiz_attempts qa WHERE qa.quiz_id = q.id) AS attempt_count, "
        "       (SELECT MAX(qa.score * 100.0 / qa.total_questions) FROM quiz_attempts qa "
        "        WHERE qa.quiz_id = q.id) AS best_percent "
        "FROM quizzes q "
        "LEFT JOIN materials m ON m.id = q.material_id "
        "WHERE q.user_id = %s "
        "ORDER BY q.created_at DESC, q.id DESC",
        (session["user_id"],),
    )
    return render_template("quizzes/mine.html", quizzes=quizzes)


# ------------------------------------------------------------------
# Take a quiz
# ------------------------------------------------------------------
@quizzes_bp.route("/<int:quiz_id>")
@login_required
def take_quiz(quiz_id):
    """Show the questions WITHOUT answers, plus the history of past attempts."""
    quiz = get_own_quiz_or_404(quiz_id)
    questions = get_questions(quiz_id)  # the template never shows correct_option
    attempts = fetch_all(
        "SELECT score, total_questions, attempted_at FROM quiz_attempts "
        "WHERE quiz_id = %s ORDER BY attempted_at DESC, id DESC",
        (quiz_id,),
    )
    for attempt in attempts:
        attempt["percent"] = percent(attempt["score"], attempt["total_questions"])
    return render_template("quizzes/take.html", quiz=quiz, questions=questions, attempts=attempts)


@quizzes_bp.route("/<int:quiz_id>/submit", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    """Mark the answers on the SERVER, save the attempt, then go to the results page."""
    get_own_quiz_or_404(quiz_id)
    questions = get_questions(quiz_id)
    if not questions:
        abort(404)

    # 1. Read one answer per question (form fields are named answer_<question id>)
    chosen_answers = {}
    for question in questions:
        answer = request.form.get(f"answer_{question['id']}", "").upper()
        if answer not in ANSWER_LETTERS:
            flash("Please answer every question before submitting.", "danger")
            return redirect(url_for("quizzes.take_quiz", quiz_id=quiz_id))
        chosen_answers[str(question["id"])] = answer

    # 2. Calculate the score using the correct answers from the database
    score = 0
    for question in questions:
        if chosen_answers[str(question["id"])] == question["correct_option"]:
            score += 1
    total = len(questions)

    # 3. Save the attempt
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO quiz_attempts (quiz_id, score, total_questions) VALUES (%s, %s, %s)",
                (quiz_id, score, total),
            )
            attempt_id = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    # 4. Remember this attempt's answers for the results page, then redirect
    #    (Post/Redirect/Get: refreshing the results page cannot save a second attempt)
    session["last_quiz_result"] = {
        "quiz_id": quiz_id,
        "attempt_id": attempt_id,
        "answers": chosen_answers,
    }
    return redirect(url_for("quizzes.quiz_result", quiz_id=quiz_id))


@quizzes_bp.route("/<int:quiz_id>/result")
@login_required
def quiz_result(quiz_id):
    """Show the score and which answers were right or wrong for the latest attempt."""
    quiz = get_own_quiz_or_404(quiz_id)

    last_result = session.get("last_quiz_result")
    if not last_result or last_result.get("quiz_id") != quiz_id:
        # Detailed answers are only kept for the attempt just submitted
        flash("Take the quiz to see your results.", "info")
        return redirect(url_for("quizzes.take_quiz", quiz_id=quiz_id))

    attempt = fetch_one(
        "SELECT score, total_questions, attempted_at FROM quiz_attempts WHERE id = %s AND quiz_id = %s",
        (last_result["attempt_id"], quiz_id),
    )
    if attempt is None:
        return redirect(url_for("quizzes.take_quiz", quiz_id=quiz_id))

    questions = get_questions(quiz_id)
    for question in questions:
        question["your_answer"] = last_result["answers"].get(str(question["id"]))
        question["is_correct"] = question["your_answer"] == question["correct_option"]

    return render_template(
        "quizzes/result.html",
        quiz=quiz,
        questions=questions,
        score=attempt["score"],
        total=attempt["total_questions"],
        score_percent=percent(attempt["score"], attempt["total_questions"]),
    )