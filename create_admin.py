"""
create_admin.py
Run this ONCE from the terminal to create the first admin account:

    python create_admin.py

Admins cannot sign up through the website (everyone who registers is a student),
so this script is the only way to create an admin.
"""
import getpass

import pymysql
from werkzeug.security import generate_password_hash

from db import get_connection

MIN_PASSWORD_LENGTH = 8


def main():
    print("=== Create StudyMate admin ===")

    full_name = input("Full name: ").strip()
    email = input("Email: ").strip().lower()
    # getpass hides the password while you type it
    password = getpass.getpass("Password: ")
    confirm_password = getpass.getpass("Confirm password: ")

    if not full_name or not email or not password:
        print("Error: all fields are required.")
        return
    if "@" not in email:
        print("Error: please enter a valid email address.")
        return
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Error: password must be at least {MIN_PASSWORD_LENGTH} characters.")
        return
    if password != confirm_password:
        print("Error: passwords do not match.")
        return

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                print("Error: a user with this email already exists.")
                return

            cursor.execute(
                "INSERT INTO users (full_name, email, password_hash, role) "
                "VALUES (%s, %s, %s, 'admin')",
                (full_name, email, generate_password_hash(password)),
            )
        connection.commit()
        print(f"Admin account created for {email}.")
    except pymysql.MySQLError as error:
        print(f"Database error: {error}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()