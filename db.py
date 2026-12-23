"""
db.py
One place for talking to MySQL.
- get_connection(): opens a new connection
- fetch_all / fetch_one / run_change: small helpers used by the route files
"""
import pymysql
from config import Config


def get_connection():
    """Open and return a new connection to the StudyMate database."""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        # Return each row as a dictionary, e.g. row["name"],
        # instead of a tuple, e.g. row[1]
        cursorclass=pymysql.cursors.DictCursor,
    )


def fetch_all(sql, params=()):
    """Run a SELECT query and return all rows as a list of dictionaries."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    finally:
        connection.close()


def fetch_one(sql, params=()):
    """Run a SELECT query and return the first row (or None)."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()
    finally:
        connection.close()


def run_change(sql, params=()):
    """
    Run an INSERT, UPDATE or DELETE query, save the change, and return the
    number of rows it changed. (Review 2, N3: lets the code check whether a
    conditional UPDATE actually happened, e.g. "add 1, but only if not locked".)
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            rows_changed = cursor.execute(sql, params)
        connection.commit()
        return rows_changed
    finally:
        connection.close()