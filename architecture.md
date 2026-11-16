# StudyMate — System Architecture

## 1. Overview
StudyMate is a server-rendered web application using a three-layer architecture:

    Browser (HTML / CSS / Bootstrap)
            ↓  HTTP request
    Flask backend (Python)  — routing, validation, sessions, business logic
            ↓  SQL (PyMySQL)
    MySQL database

Flask builds each page from Jinja2 templates and sends complete HTML to the browser.
There is no separate frontend framework.

Planned AI flow (Phase 8):

    Student → Flask route → AI service module → External AI API → Flask → Browser

## 2. Folder structure (as of Phase 4)

       StudyMate/
    ├── app.py               # Creates the Flask app, registers Blueprints, error handlers
    ├── config.py            # Reads settings from .env; upload folder and size limit
    ├── db.py                # get_connection(), fetch_all(), fetch_one(), run_change()
    ├── create_admin.py      # One-time terminal script to create an admin
    ├── routes/
    │   ├── auth.py          # Register, login, logout (Blueprint "auth")
    │   ├── student.py       # Dashboard, subjects, bookmarks (Blueprint "student")
    │   └── materials.py     # Upload, browse/search, view, download, delete (Blueprint "materials")
    ├── utils/
    │   ├── auth_helpers.py  # login_required, admin_required
    │   └── file_helpers.py  # PDF checks, random filenames
    ├── templates/
    │   ├── base.html        # Shared layout: navbar, flash messages, footer
    │   ├── index.html       # Home page
    │   ├── dashboard.html   # Student dashboard
    │   ├── bookmarks.html   # Student's bookmarks
    │   ├── partials/        # material_card.html, status_badge.html
    │   ├── subjects/        # list.html, detail.html
    │   ├── materials/       # list.html, upload.html, detail.html, mine.html
    │   ├── auth/            # login.html, register.html
    │   └── admin/           # dashboard.html (placeholder)
    ├── static/css/style.css
    ├── uploads/             # Uploaded PDFs, random names (NOT committed)
    ├── database/
    │   ├── schema.sql       # Table definitions
    │   └── seed.sql         # Sample data
    ├── .env                 # Secrets (NOT committed)
    ├── .env.example         # Variable names only
    └── requirements.txt     # Python packages
## 3. Key design decisions
| Decision | Reason |
|----------|--------|
| Flask (not Django) | Small and simple; easier to understand and explain |
| Raw SQL with PyMySQL (no ORM) | Shows real SQL clearly; parameterised queries prevent SQL injection |
| One `get_connection()` in `db.py` | All database settings in one place |
| Blueprints (`routes/`) | Each module has its own routes file, so `app.py` stays small |
| Secrets in `.env` | API keys and passwords never appear in source code or GitHub |
| Server-side sessions via Flask's signed cookie | Built into Flask; no extra library needed |

## 4. Authentication flow (Phase 4)

**Registration**

    Form → validate input → check email not used → hash password
         → INSERT user (role = student) → redirect to login

**Login**

    Form → find user by email → check_password_hash → check is_active
         → session.clear() → store user_id, full_name, role
         → admin → /admin   |   student → /dashboard

**Page protection**

    Request → login_required / admin_required → allowed? → show page
                                               → not allowed → redirect + message

## 5. Configuration (.env variables)
`FLASK_SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `GEMINI_API_KEY`