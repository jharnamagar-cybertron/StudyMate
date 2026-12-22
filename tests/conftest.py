"""
tests/conftest.py
Shared setup for all tests (pytest loads this file automatically).

The tests use a SEPARATE database (studymate_test). Before every test it is
rebuilt from database/schema.sql and filled with a few test users and
materials, so every test starts from the same known state.
Your real studymate database is never touched.
"""
import os
from pathlib import Path

# ------------------------------------------------------------------
# 1. Settings that must be in place BEFORE the app is imported.
#    config.py calls load_dotenv(), which never overrides a variable that
#    is already set, so these values win over the ones in .env.
# ------------------------------------------------------------------
os.environ["DB_NAME"] = os.environ.get("TEST_DB_NAME", "studymate_test")
os.environ.setdefault("FLASK_SECRET_KEY", "test-only-secret-key-" + "x" * 40)
os.environ["GEMINI_API_KEY"] = ""   # tests must never call the real AI
os.environ["GEMINI_MODEL"] = ""

# Safety net: refuse to run against a database that isn't a test database,
# because the setup below DROPS every table.
if not os.environ["DB_NAME"].endswith("_test"):
    raise RuntimeError("Tests must use a database whose name ends with _test.")

import pytest  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

from app import app as flask_app  # noqa: E402
from db import get_connection  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_PASSWORD = "Password123"


# ------------------------------------------------------------------
# 2. Database setup
# ------------------------------------------------------------------
def rebuild_database():
    """Drop and re-create every table by running database/schema.sql."""
    sql = (PROJECT_DIR / "database" / "schema.sql").read_text()
    # Remove comment lines, then split the file into single statements
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    statements = [part.strip() for part in "\n".join(lines).split(";") if part.strip()]

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
        connection.commit()
    finally:
        connection.close()


def add_test_data():
    """Add test users, a subject and two materials. Returns their ids."""
    ids = {}
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            users = [
                ("student", "Student One", "student@test.com", "student"),
                ("other", "Student Two", "other@test.com", "student"),
                ("admin", "Test Admin", "admin@test.com", "admin"),
            ]
            for key, name, email, role in users:
                cursor.execute(
                    "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                    (name, email, generate_password_hash(TEST_PASSWORD), role),
                )
                ids[key] = cursor.lastrowid

            cursor.execute("INSERT INTO subjects (name) VALUES ('Artificial Intelligence')")
            ids["subject"] = cursor.lastrowid

            # Both materials are uploaded by "Student One"
            for status in ["approved", "pending"]:
                cursor.execute(
                    "INSERT INTO materials "
                    "(user_id, subject_id, title, original_filename, stored_filename, status) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (ids["student"], ids["subject"], f"{status.title()} notes",
                     f"{status}.pdf", f"{status}-test.pdf", status),
                )
                ids[status] = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()
    return ids


# ------------------------------------------------------------------
# 3. Fixtures: things a test can ask for by naming them as a parameter
# ------------------------------------------------------------------
@pytest.fixture
def ids():
    """A fresh database for this test. Returns the ids of the test data."""
    rebuild_database()
    return add_test_data()


@pytest.fixture
def client(ids, tmp_path):
    """A fake browser that sends requests to the app (no real server needed)."""
    flask_app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,        # forms in tests have no CSRF token
        UPLOAD_FOLDER=str(tmp_path),   # a temporary folder, deleted after the test
    )
    with flask_app.test_client() as test_client:
        yield test_client


@pytest.fixture
def login(client):
    """Log the test client in: login("student@test.com")."""
    def do_login(email, password=TEST_PASSWORD):
        return client.post("/login", data={"email": email, "password": password})
    return do_login