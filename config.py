"""
config.py
Reads settings from the .env file, so secrets never appear in our source code.
"""
import os
from dotenv import load_dotenv

# Read .env and load its values as environment variables
load_dotenv()


class Config:
    # Used by Flask to sign session cookies (keeps logins secure)
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

    # MySQL settings (used from Phase 3)
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME", "studymate")

    # Gemini AI settings (used in the AI phase)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")