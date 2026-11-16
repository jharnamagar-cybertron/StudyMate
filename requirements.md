# StudyMate — System Architecture

## 1. Overview
StudyMate is a server-rendered web application using a three-layer architecture:

    Browser (HTML / CSS / Bootstrap)
            ↓  HTTP request
    Flask backend (Python)  — routing, validation, sessions, permissions, file handling
            ↓  SQL (PyMySQL)
    MySQL database
            +
    uploads/ folder          — uploaded PDF files (stored on disk, not in the database)

Flask builds each page from Jinja2 templates and sends complete HTML to the browser.
There is no separate frontend framework.

Planned AI flow (Phase 8):

    Student → Flask route → AI service module → External AI API → Flask → Browser

## 2. Folder structure (as of Phase 7)

    StudyMate/
    ├── app.py               # Creates the Flask app, registers Blueprints, error handlers
    ├── config.py            # Reads settings from .env; upload folder and size limit
    ├── db.py                # get_connection(), fetch_all(), fetch_one(), run_change()
    ├── create_admin.py      # One-time terminal script to create an admin
    ├── routes/
    │   ├── auth.py          # Register, login, logout (Blueprint "auth")
    │   ├── student.py       # Dashboard, subjects, bookmarks (Blueprint "student")
    │   ├── materials.py     # Upload, browse/search, view, download, delete (Blueprint "materials")
    │   └── admin.py         # Admin dashboard, approvals, users, subjects (Blueprint "admin")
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
    │   └── admin/           # dashboard, materials, users, subjects, subject_form
    ├── static/css/style.css
    ├── uploads/             # Uploaded PDFs, random names (NOT committed)
    ├── database/
    │   ├── schema.sql       # Table definitions
    │   └── seed.sql         # Sample data
    ├── .env                 # Secrets (NOT committed)
    ├── .env.example         # Variable names only
    └── requirements.txt     # Python packages

## 3. Blueprints and routes

| Blueprint | URL | Purpose | Access |
|-----------|-----|---------|--------|
| (app) | `/` | Home page | Everyone |
| auth | `/register`, `/login`, `/logout` | Accounts and sessions | Everyone |
| student | `/dashboard` | Student dashboard | Logged in (admins redirected to /admin/) |
| student | `/subjects`, `/subjects/<id>` | Browse subjects | Logged in |
| student | `/bookmarks`, `/bookmarks/<id>/add`, `/remove` | Bookmarks | Logged in |
| materials | `/materials/` | Browse and search approved materials | Logged in |
| materials | `/materials/upload` | Upload a PDF | Logged in |
| materials | `/materials/mine` | Own uploads with status | Logged in |
| materials | `/materials/<id>`, `/view`, `/download` | Details, open, download | See permissions below |
| materials | `/materials/<id>/delete` | Delete material and file | Uploader or admin |
| admin | `/admin/` | Admin dashboard | Admin |
| admin | `/admin/materials`, `/approve`, `/reject` | Material approval | Admin |
| admin | `/admin/users` | Read-only user list | Admin |
| admin | `/admin/subjects`, `/new`, `/edit`, `/delete` | Subject management | Admin |

All routes that change data use **POST**.

## 4. Key design decisions

| Decision | Reason |
|----------|--------|
| Flask (not Django) | Small and simple; easier to understand and explain |
| Raw SQL with PyMySQL (no ORM) | Shows real SQL clearly; parameterised queries prevent SQL injection |
| Database helpers in `db.py` | One place for connections and queries; route files stay short |
| Blueprints (`routes/`) | Each module has its own routes file, so `app.py` stays small |
| Secrets in `.env` | API keys and passwords never appear in source code or GitHub |
| Flask's signed session cookie | Built into Flask; no extra library needed |
| PDFs on disk, details in MySQL | Databases are not meant for large files; the table stores names and status |
| `uploads/` outside `static/` | Files are served only through routes that check permissions |
| Random UUID filenames | Prevents path tricks and overwriting files with the same name |
| Admin approval for student uploads | Keeps shared content appropriate and relevant |

## 5. Authentication flow (Phase 4)

**Registration**

    Form → validate input → check email not used → hash password
         → INSERT user (role = student) → redirect to login

**Login**

    Form → find user by email → check_password_hash → check is_active
         → session.clear() → store user_id, full_name, role
         → admin → /admin/   |   student → /dashboard

**Page protection**

    Request → login_required / admin_required → allowed? → show page
                                               → not allowed → redirect + message

## 6. Material upload and approval flow (Phases 6–7)

    Upload form → validate title and subject
                → check .pdf extension → check file starts with %PDF-
                → save file to uploads/<random-uuid>.pdf
                → INSERT into materials
                      admin upload   → status = approved
                      student upload → status = pending
                → (if the INSERT fails, the saved file is deleted)

    Admin → Approve → status = approved → visible to all students
          → Reject  → status = rejected → visible only to uploader and admins

    Delete (uploader or admin) → DELETE row (bookmarks and quizzes removed by CASCADE)
                               → delete file from uploads/

## 7. Permissions

| Action | Student (own material) | Student (other's material) | Admin |
|--------|------------------------|----------------------------|-------|
| See approved material | Yes | Yes | Yes |
| See pending / rejected material | Yes | No (404) | Yes |
| View / download PDF | Same as "see" | Same as "see" | Yes |
| Bookmark | Approved only | Approved only | Approved only |
| Delete material | Yes | No (403) | Yes |
| Approve / reject | No | No | Yes |
| Manage subjects, view users | No | No | Yes |

## 8. Security measures (implemented)
- Passwords hashed with Werkzeug (scrypt with salt)
- Parameterised SQL queries everywhere (`%s` placeholders)
- Server-side validation of all form input
- Role checks with `login_required` and `admin_required`
- Session cookie: HttpOnly and SameSite=Lax
- Upload checks: extension, PDF signature, 20 MB size limit, random filenames
- Redirects after actions only allowed to paths on our own site (prevents open redirects)
- Secrets in `.env`, which is listed in `.gitignore`

Planned for Phase 10: CSRF tokens, and a review of the GET logout link.

## 9. Configuration

**.env variables:** `FLASK_SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `GEMINI_API_KEY`

**config.py settings:**
- `UPLOAD_FOLDER`: the `uploads/` folder inside the project
- `MAX_CONTENT_LENGTH`: 20 MB upload limit