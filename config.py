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


class Config:
    # Used by Flask to sign session cookies (keeps logins secure)
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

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