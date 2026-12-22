# StudyMate

AI-Powered Student Learning and Study Material Management System (BCA 6th Semester Project).

Students can upload and share study materials (PDFs). An admin approves materials before other students can see them. Students can search and bookmark materials, and use AI to summarise notes, generate quizzes, and ask questions about their notes.

## Tech stack

Python, Flask, MySQL, HTML, CSS, JavaScript, Bootstrap, Gemini API.

## Requirements

- Python 3.10 or newer
- MySQL 8 (running locally)
- A free Gemini API key from Google AI Studio: https://aistudio.google.com/apikey

## Setup

### 1. Clone the repository

```
git clone https://github.com/jharnamagar-cybertron/StudyMate.git
cd StudyMate
```

### 2. Create and activate a virtual environment

macOS / Linux:
```
python3 -m venv venv
source venv/bin/activate
```

Windows:
```
python -m venv venv
venv\Scripts\activate
```

### 3. Install packages

```
pip install -r requirements.txt
```

### 4. Create the database and a database user

Log in to MySQL as root:
```
mysql -u root -p
```

Then run (choose your own password):
```sql
CREATE DATABASE studymate CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'studymate_user'@'localhost' IDENTIFIED BY 'your_db_password';
GRANT ALL PRIVILEGES ON studymate.* TO 'studymate_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 5. Create the tables and load the starting data

The schema creates all seven tables. The seed file adds the default subjects.
```
mysql -u studymate_user -p studymate < database/schema.sql
mysql -u studymate_user -p studymate < database/seed.sql
```

Check that the tables exist:
```
mysql -u studymate_user -p studymate -e "SHOW TABLES;"
```

### 6. Create your `.env` file

Copy the example file:
```
cp .env.example .env
```
(Windows: `copy .env.example .env`)

Generate a strong secret key:
```
python -c "import secrets; print(secrets.token_hex(32))"
```

Open `.env` and fill in every value:
```
FLASK_SECRET_KEY=paste-the-64-character-key-from-the-command-above
DB_HOST=localhost
DB_PORT=3306
DB_USER=studymate_user
DB_PASSWORD=your_db_password
DB_NAME=studymate
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_FALLBACK_MODEL=gemini-2.5-flash-lite
```

Important:
- The app will **refuse to start** if `FLASK_SECRET_KEY` is missing, is an example value such as `change-me`, or is shorter than 32 characters. This protects the session cookies from being forged.
- `GEMINI_MODEL` is the main model. `GEMINI_FALLBACK_MODEL` is used if the main model is busy or fails. Use any text models available on your key, for example `gemini-2.5-flash` and `gemini-2.5-flash-lite`. Model names change over time; see the current list at https://ai.google.dev/gemini-api/docs/models
- Never commit `.env` to GitHub. It is already listed in `.gitignore`.

### 7. Create the first admin account

Admins cannot register through the website. Create one from the command line:
```
python create_admin.py
```
Follow the prompts for name, email and password.

### 8. Run the app

```
flask --app app run --debug --port 5001
```

Open http://127.0.0.1:5001

### 9. Quick check

1. Register a student account and log in.
2. Upload a PDF. It shows as **Pending**.
3. Log out, log in as the admin, and approve the material.
4. Log back in as the student, open the material, and try **Summarise**, **Generate quiz** and **Ask My Notes**.

## Troubleshooting

| Problem | Likely cause |
|---|---|
| `RuntimeError: FLASK_SECRET_KEY ...` on start | `FLASK_SECRET_KEY` in `.env` is missing, still the example, or too short. Generate one (step 6). |
| Registration fails / "table doesn't exist" | Step 5 was skipped. Load `schema.sql` and `seed.sql`. |
| `Access denied for user` | `DB_USER` / `DB_PASSWORD` in `.env` don't match step 4. |
| AI features show an error message | `GEMINI_API_KEY` is missing or invalid, or `GEMINI_MODEL` is not a valid model name. |

## Project documents

These are in the main project folder: `requirements.md`, `architecture.md`, `database.md`, `testing.md`, `viva-notes.md`, and `PROJECT_STATUS.md`.