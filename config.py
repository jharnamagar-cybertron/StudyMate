"""
config.py
Reads settings from the .env file, so secrets never appear in our source code.
"""
import os
from dotenv import load_dotenv

# Read .env and load its values as environment variables
load_dotenv()

# The folder this file is in (the StudyMate project folder)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


# --- Secret key safety check (review issue #1, S1) ---
# Flask signs the session cookie with this key. If the key is weak or is an
# example value from our own docs, anyone could forge an admin login cookie.
# So the app refuses to start unless the key is long and not a known example.
_secret_key = os.getenv("FLASK_SECRET_KEY", "")
_weak_keys = {
    "change-me", "changeme", "secret", "dev", "test",
    # Placeholders that appear in documentation (Review 2, N1): someone who copies
    # the example without replacing it must not get a key everyone can read
    "paste-the-64-character-key-from-the-command-above",
    "your-secret-key", "your-64-character-key",
}

if _secret_key.lower() in _weak_keys or len(_secret_key) < 32:
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing, is an example value, or is shorter than 32 characters. "
        "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\" "
        "and put it in your .env file."
    )


class Config:
    # Used by Flask to sign session cookies (keeps logins secure).
    # Already checked above, so we know it is strong.
    SECRET_KEY = _secret_key

    # MySQL settings (used from Phase 3)
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME", "studymate")

    # File uploads (Phase 6)
    # Uploaded PDFs are saved here. It is NOT inside static/, so files can only
    # be opened through our routes, which check permissions first.
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    # Largest upload allowed: 20 MB. Bigger requests are rejected by Flask.
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024

    # Gemini AI settings (Phase 8)
    # The model name is kept in .env so it can be changed without editing code.
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL")
    # Optional backup model, used when the main model is busy or out of quota
    GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL")