"""
services/ai_service.py
The ONLY place in StudyMate that talks to the external AI (Google Gemini).
Routes call the functions here; they never call Gemini directly.

Every problem (missing key, no internet, timeout, rate limit, empty answer)
is turned into an AIServiceError with a message that is safe to show to users.

Phase 11, Step 2: the three AI functions receive a "material" dictionary made by
pdf_service.prepare_for_ai(). Usually it holds the PDF itself, which is attached
to the request so Gemini can read equations, tables and diagrams. If the PDF was
too big to attach, it holds the extracted text instead.
"""
import json
import logging
import time

from google import genai
from google.genai import errors, types

from config import Config
from services.prompts import (ASK_PROMPT, PDF_MATERIAL, QUIZ_PROMPT, SUMMARY_PROMPT,
                              TEXT_MATERIAL)

logger = logging.getLogger(__name__)

# Text mode only: this many characters of a document are sent to the AI (about 15-20 pages).
# This keeps requests within free-tier limits and keeps answers fast.
MAX_TEXT_CHARACTERS = 40_000

# Stop waiting for the AI after this many seconds
# (90, not 60: reading PDF pages takes longer than reading plain text)
TIMEOUT_SECONDS = 90

# When Google is busy (error 503), try each model this many times,
# waiting this many seconds between tries
MAX_ATTEMPTS_PER_MODEL = 2
RETRY_WAIT_SECONDS = 3

SHORTENED_NOTE = "(Summary based on the first part of this document.)"

# Quizzes: we ask for 10 questions and need at least 8 good ones to save the quiz
QUIZ_QUESTIONS_TO_REQUEST = 10
MIN_QUIZ_QUESTIONS = 8
MAX_QUESTION_LENGTH = 1000  # quiz_questions.question_text is TEXT
MAX_OPTION_LENGTH = 500     # quiz_questions.option_a..option_d are VARCHAR(500)


class AIServiceError(Exception):
    """Raised when the AI request fails. The message is safe to show to users."""


def shorten_text(text):
    """Return (text that fits the limit, True if the text had to be shortened)."""
    if len(text) <= MAX_TEXT_CHARACTERS:
        return text, False
    return text[:MAX_TEXT_CHARACTERS], True


def clean_for_prompt(text):
    """
    Prompt injection protection (review issue #1).
    Our prompts put text material and the question inside triple quotes.
    If the text itself contained triple quotes, it could close that block
    early and add its own "instructions". So we turn every run of three or
    more quote marks into a single one. The loop handles runs like six quotes.
    """
    while '"""' in text:
        text = text.replace('"""', '"')
    return text


def material_for_prompt(material):
    """
    Return (the material part of the prompt, True if the material was shortened).
    PDF mode: a short note saying the PDF is attached.
    Text mode: the text, shortened and cleaned, inside triple quotes.
    """
    if material.get("pdf_bytes"):
        return PDF_MATERIAL, material.get("shortened", False)

    text, was_cut = shorten_text(material.get("text") or "")
    text = clean_for_prompt(text)  # Prompt injection
    return TEXT_MATERIAL.format(text=text), was_cut or material.get("shortened", False)


def read_reply(response):
    """Return the text from Gemini's response, or raise AIServiceError if it is empty."""
    try:
        reply = (response.text or "").strip()
    except Exception:
        reply = ""
    if not reply:
        raise AIServiceError("The AI returned an empty answer. Please try again.")
    return reply


def ask_gemini(prompt, want_json=False, pdf_bytes=None):
    """
    Send one prompt to Gemini and return its text reply, or raise AIServiceError.

    pdf_bytes: if given, the PDF is attached to the request (Phase 11, Step 2).

    If Google is busy (error 503 "high demand"), we wait a few seconds and try again.
    If the main model is still busy or its rate limit is used up, we try the
    backup model (GEMINI_FALLBACK_MODEL in .env), if one is set.

    want_json=True asks Gemini to reply in JSON format (used for quizzes).
    """
    if not Config.GEMINI_API_KEY or not Config.GEMINI_MODEL:
        raise AIServiceError("The AI service is not set up. Please contact the admin.")

    client = genai.Client(
        api_key=Config.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000),  # milliseconds
    )

    # Ask for a JSON reply when needed; otherwise use the normal settings
    request_config = None
    if want_json:
        request_config = types.GenerateContentConfig(response_mime_type="application/json")

    # What we send: the PDF (if any) first, then the written instructions
    contents = prompt
    if pdf_bytes:
        contents = [types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"), prompt]

    model_names = [Config.GEMINI_MODEL]
    if Config.GEMINI_FALLBACK_MODEL:
        model_names.append(Config.GEMINI_FALLBACK_MODEL)

    for model_name in model_names:
        for attempt_number in range(1, MAX_ATTEMPTS_PER_MODEL + 1):
            try:
                response = client.models.generate_content(
                    model=model_name, contents=contents, config=request_config
                )
            except errors.ServerError as error:
                # 5xx: a problem on Google's side, often "high demand". Wait, then try again.
                logger.warning("Gemini server error (%s, attempt %s): %s", model_name, attempt_number, error)
                if attempt_number < MAX_ATTEMPTS_PER_MODEL:
                    time.sleep(RETRY_WAIT_SECONDS)
                continue
            except errors.ClientError as error:
                # 4xx: a problem with our request
                logger.warning("Gemini client error (%s): %s", model_name, error)
                if error.code == 429:
                    break  # this model's rate limit is used up: move on to the backup model
                raise AIServiceError("The AI service rejected the request. Please contact the admin.")
            except Exception as error:
                # No internet, timeout, or anything unexpected
                logger.warning("Gemini request failed (%s): %s", model_name, error)
                raise AIServiceError("The AI service could not be reached or took too long. Please try again.")
            else:
                return read_reply(response)

    # Every model we tried was busy or out of quota
    raise AIServiceError("The AI service is very busy right now. Please wait a minute and try again.")


def summarise(material):
    """Return a summary of the material, or raise AIServiceError."""
    material_part, was_shortened = material_for_prompt(material)
    summary = ask_gemini(
        SUMMARY_PROMPT.format(material=material_part),
        pdf_bytes=material.get("pdf_bytes"),
    )
    if was_shortened:
        summary = summary + "\n\n" + SHORTENED_NOTE
    return summary


# ------------------------------------------------------------------
# Quiz generation
# ------------------------------------------------------------------
def clean_question(item):
    """
    Check one question from the AI. Return it as a tidy dictionary,
    or None if anything is missing or wrong (the question is then skipped).
    """
    if not isinstance(item, dict):
        return None

    question = str(item.get("question", "")).strip()
    options = {}
    for letter in ["a", "b", "c", "d"]:
        options[letter] = str(item.get("option_" + letter, "")).strip()
    correct_option = str(item.get("correct_option", "")).strip().upper()

    if not question or len(question) > MAX_QUESTION_LENGTH:
        return None
    if any(not text or len(text) > MAX_OPTION_LENGTH for text in options.values()):
        return None
    if correct_option not in ["A", "B", "C", "D"]:
        return None
    # The 4 options must all be different
    if len({text.lower() for text in options.values()}) < 4:
        return None

    return {
        "question_text": question,
        "option_a": options["a"],
        "option_b": options["b"],
        "option_c": options["c"],
        "option_d": options["d"],
        "correct_option": correct_option,
    }


def generate_quiz_questions(material):
    """
    Ask the AI for multiple-choice questions about the material.
    Return a list of at least MIN_QUIZ_QUESTIONS checked questions, or raise AIServiceError.
    """
    material_part, _ = material_for_prompt(material)
    prompt = QUIZ_PROMPT.format(question_count=QUIZ_QUESTIONS_TO_REQUEST, material=material_part)
    reply = ask_gemini(prompt, want_json=True, pdf_bytes=material.get("pdf_bytes"))

    # Some models wrap JSON in ```json ... ``` even when asked not to
    reply = reply.strip()
    if reply.startswith("```"):
        reply = reply.strip("`")
        if reply.lower().startswith("json"):
            reply = reply[4:]

    try:
        data = json.loads(reply)
    except ValueError:
        logger.warning("Quiz reply was not valid JSON: %s", reply[:200])
        raise AIServiceError("The AI returned the quiz in the wrong format. Please try again.")

    # The reply must be {"questions": [ ... ]}. Anything else (null, a string,
    # a number, a missing key) is treated as a wrong format instead of crashing.
    # (Review issue #1, B3)
    raw_questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(raw_questions, list):
        logger.warning("Quiz reply had no questions list: %s", reply[:200])
        raise AIServiceError("The AI returned the quiz in the wrong format. Please try again.")

    good_questions = []
    seen_questions = set()  # question texts already used, in lower case
    for item in raw_questions:
        cleaned = clean_question(item)
        if cleaned is None:
            continue

        # Skip duplicate questions (same text, ignoring upper/lower case)
        question_key = cleaned["question_text"].lower()
        if question_key in seen_questions:
            continue
        seen_questions.add(question_key)

        good_questions.append(cleaned)

    if len(good_questions) < MIN_QUIZ_QUESTIONS:
        logger.warning("Only %s good quiz questions out of %s", len(good_questions), len(raw_questions))
        raise AIServiceError("The AI could not create enough good questions. Please try again.")

    return good_questions[:QUIZ_QUESTIONS_TO_REQUEST]


# ------------------------------------------------------------------
# Ask My Notes
# ------------------------------------------------------------------
def answer_question(material, question):
    """Answer a student's question about the material, or raise AIServiceError."""
    material_part, _ = material_for_prompt(material)
    question = clean_for_prompt(question)  # Prompt injection
    return ask_gemini(
        ASK_PROMPT.format(material=material_part, question=question),
        pdf_bytes=material.get("pdf_bytes"),
    )