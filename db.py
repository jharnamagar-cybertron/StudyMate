"""
db.py
One place for connecting to MySQL. Routes call get_connection()
whenever they need the database.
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