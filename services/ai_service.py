"""
services/ai_service.py
The ONLY place in StudyMate that talks to the external AI (Google Gemini).
Routes call the functions here; they never call Gemini directly.

Every problem (missing key, no internet, timeout, rate limit, empty answer)
is turned into an AIServiceError with a message that is safe to show to users.
"""
import logging
import time

from google import genai
from google.genai import errors, types

from config import Config
from services.prompts import SUMMARY_PROMPT

logger = logging.getLogger(__name__)

# Only this many characters of a document are sent to the AI (about 15-20 pages).
# This keeps requests within free-tier limits and keeps answers fast.
MAX_TEXT_CHARACTERS = 40_000

# Stop waiting for the AI after this many seconds
TIMEOUT_SECONDS = 60

# When Google is busy (error 503), try each model this many times,
# waiting this many seconds between tries
MAX_ATTEMPTS_PER_MODEL = 2
RETRY_WAIT_SECONDS = 3

SHORTENED_NOTE = "(Summary based on the first part of this document.)"


class AIServiceError(Exception):
    """Raised when the AI request fails. The message is safe to show to users."""


def shorten_text(text):
    """Return (text that fits the limit, True if the text had to be shortened)."""
    if len(text) <= MAX_TEXT_CHARACTERS:
        return text, False
    return text[:MAX_TEXT_CHARACTERS], True


def read_reply(response):
    """Return the text from Gemini's response, or raise AIServiceError if it is empty."""
    try:
        reply = (response.text or "").strip()
    except Exception:
        reply = ""
    if not reply:
        raise AIServiceError("The AI returned an empty answer. Please try again.")
    return reply


def ask_gemini(prompt):
    """
    Send one prompt to Gemini and return its text reply, or raise AIServiceError.

    If Google is busy (error 503 "high demand"), we wait a few seconds and try again.
    If the main model is still busy or its rate limit is used up, we try the
    backup model (GEMINI_FALLBACK_MODEL in .env), if one is set.
    """
    if not Config.GEMINI_API_KEY or not Config.GEMINI_MODEL:
        raise AIServiceError("The AI service is not set up. Please contact the admin.")

    client = genai.Client(
        api_key=Config.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000),  # milliseconds
    )

    model_names = [Config.GEMINI_MODEL]
    if Config.GEMINI_FALLBACK_MODEL:
        model_names.append(Config.GEMINI_FALLBACK_MODEL)

    for model_name in model_names:
        for attempt_number in range(1, MAX_ATTEMPTS_PER_MODEL + 1):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt)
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


def summarise(document_text):
    """Return a summary of the document text, or raise AIServiceError."""
    text, was_shortened = shorten_text(document_text)
    summary = ask_gemini(SUMMARY_PROMPT.format(text=text))
    if was_shortened:
        summary = summary + "\n\n" + SHORTENED_NOTE
    return summary