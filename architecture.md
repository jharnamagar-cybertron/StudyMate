# StudyMate — System Architecture

## 1. Overview
StudyMate is a server-rendered web application using a three-layer architecture,
plus an external AI service:

    Browser (HTML / CSS / Bootstrap)
            ↓  HTTP request
    Flask backend (Python)  — routing, validation, sessions, permissions, file handling
            ↓  SQL (PyMySQL)                 ↓  HTTPS (google-genai)
    MySQL database                    Google Gemini API (external AI model)
            +
    uploads/ folder          — uploaded PDF files (stored on disk, not in the database)

Flask builds each page from Jinja2 templates and sends complete HTML to the browser.
There is no separate frontend framework.

## 2. AI flow (Phase 8)

    Student clicks an AI button (POST)
       ↓
    routes/ai.py              — checks login and permission
       ↓
    services/pdf_service.py   — reads the PDF's text (pypdf)
       ↓
    services/ai_service.py    — limits text to 40,000 characters, builds the prompt
                                (services/prompts.py), calls Gemini, retries / uses the
                                backup model, converts errors to friendly messages
       ↓
    Google Gemini API
       ↓
    routes/ai.py              — validates, saves (summary / quiz) or shows (answer)
       ↓
    Browser

StudyMate does NOT train an AI model. It integrates an existing model through an API.

## 3. Folder structure (as of Phase 9)

    StudyMate/
    ├── app.py               # Creates the Flask app, registers Blueprints, error handlers
    ├── config.py            # Reads settings from .env; upload and AI settings
    ├── db.py                # get_connection(), fetch_all(), fetch_one(), run_change()
    ├── create_admin.py      # One-time terminal script to create an admin
    ├── check_ai.py          # One-time script to test the Gemini setup
    ├── routes/
    │   ├── auth.py          # Register, login, logout (Blueprint "auth")
    │   ├── student.py       # Dashboard, subjects, bookmarks (Blueprint "student")
    │   ├── materials.py     # Upload, browse/search, view, download, delete (Blueprint "materials")
    │   ├── admin.py         # Admin dashboard, approvals, users, subjects (Blueprint "admin")
    │   ├── ai.py            # Summary, quiz generation, Ask My Notes (Blueprint "ai")
    │   └── quizzes.py       # Take quizzes, results, history (Blueprint "quizzes")
    ├── services/
    │   ├── pdf_service.py   # Extract text from PDFs
    │   ├── ai_service.py    # The only module that talks to Gemini
    │   └── prompts.py       # All AI prompts
    ├── utils/
    │   ├── auth_helpers.py  # login_required, admin_required
    │   └── file_helpers.py  # PDF checks, random filenames
    ├── templates/
    │   ├── base.html        # Shared layout: navbar, flash messages, footer
    │   ├── index.html       # Home page
    │   ├── dashboard.html   # Student dashboard (progress, recent results)
    │   ├── bookmarks.html   # Student's bookmarks
    │   ├── partials/        # material_card.html, status_badge.html
    │   ├── subjects/        # list.html, detail.html
    │   ├── materials/       # list.html, upload.html, detail.html, mine.html
    │   ├── quizzes/         # mine.html, take.html, result.html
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

## 4. Blueprints and routes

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
| materials | `/materials/<id>`, `/view`, `/download` | Details, open, download | See permissions |
| materials | `/materials/<id>/delete` | Delete material and file | Uploader or admin |
| admin | `/admin/` | Admin dashboard | Admin |
| admin | `/admin/materials`, `/approve`, `/reject` | Material approval | Admin |
| admin | `/admin/users` | Read-only user list | Admin |
| admin | `/admin/subjects`, `/new`, `/edit`, `/delete` | Subject management | Admin |
| ai | `/ai/materials/<id>/summary` | Generate / regenerate summary | Can view material (regenerate: uploader or admin) |
| ai | `/ai/materials/<id>/quiz` | Generate a private quiz | Can view material |
| ai | `/ai/materials/<id>/ask` | Ask My Notes | Can view material |
| quizzes | `/quizzes/` | My quizzes (attempts, best score) | Logged in (own quizzes) |
| quizzes | `/quizzes/<id>` | Take quiz + attempt history | Quiz owner only |
| quizzes | `/quizzes/<id>/submit` | Mark answers, save attempt | Quiz owner only |
| quizzes | `/quizzes/<id>/result` | Score and answer review | Quiz owner only |

All routes that change data or call the AI use **POST**.

## 5. Key design decisions

| Decision | Reason |
|----------|--------|
| Flask (not Django) | Small and simple; easier to understand and explain |
| Raw SQL with PyMySQL (no ORM) | Shows real SQL clearly; parameterised queries prevent SQL injection |
| Database helpers in `db.py` | One place for connections and queries |
| Blueprints (`routes/`) | Each module has its own routes file, with one clear job |
| Service layer (`services/`) | AI and PDF logic separate from web routes; provider can be changed in one file |
| Prompts in one file | Easy to read and improve (prompt engineering) |
| Model names in `.env` | Google renames/retires models; change without editing code |
| Lite Gemini models + backup | Full models were often overloaded on the free tier |
| Summaries saved in the database | One AI call per material; faster; saves quota |
| Quiz questions validated + transaction | AI output can be wrong; no half-saved quizzes |
| Server-side quiz scoring | Students cannot fake answers or scores |
| Post/Redirect/Get for quiz submission | Refreshing results never saves a duplicate attempt |
| Only scores stored per attempt | Avoids an extra table; review shown right after submitting |
| No vector database / embeddings | Questions are about one material that fits in one request |
| Secrets in `.env` | API keys and passwords never appear in source code or GitHub |
| PDFs on disk, details in MySQL | Databases are not meant for large files |
| `uploads/` outside `static/` | Files are served only through routes that check permissions |
| Random UUID filenames | Prevents path tricks and overwriting files |
| Admin approval for student uploads | Keeps shared content appropriate |

## 6. Authentication flow (Phase 4)

    Registration: form → validate → check email unused → hash password
                  → INSERT user (role = student) → login page

    Login: form → find user → check_password_hash → check is_active
           → session.clear() → store user_id, full_name, role
           → admin → /admin/   |   student → /dashboard

    Page protection: login_required / admin_required → allowed → page
                                                     → not allowed → redirect + message

## 7. Material upload and approval flow (Phases 6–7)

    Upload → validate title/subject → check .pdf + %PDF- signature
           → save uploads/<uuid>.pdf → INSERT (admin: approved, student: pending)
           → (if the INSERT fails, the saved file is deleted)

    Admin → Approve → visible to all   |   Reject → visible to uploader and admins only

    Delete (uploader or admin) → DELETE row (bookmarks, quizzes, attempts removed by CASCADE)
                               → delete file

## 8. Quiz flow (Phases 8–9)

    Generate quiz (AI) → 10 questions requested in JSON → each validated (at least 8 kept)
                       → quiz + questions saved in one transaction
                       → /quizzes/<id> (take quiz, no answers shown)

    Submit (POST) → server compares answers with correct_option → score
                  → INSERT INTO quiz_attempts → chosen answers kept in session
                  → redirect → /quizzes/<id>/result (score + review)   [Post/Redirect/Get]

    Progress → COUNT / AVG / MAX over quiz_attempts joined with quizzes (user_id)
             → dashboard, My quizzes, attempt history

## 9. Permissions

| Action | Student (own material) | Student (other's material) | Admin |
|--------|------------------------|----------------------------|-------|
| See approved material | Yes | Yes | Yes |
| See pending / rejected material | Yes | No (404) | Yes |
| Bookmark | Approved only | Approved only | Approved only |
| Delete material | Yes | No (403) | Yes |
| First AI summary | Yes | If they can see it | Yes |
| Regenerate AI summary | Yes | No | Yes |
| Generate quiz / Ask My Notes | Yes | If they can see it | Yes |
| Take a quiz / see its attempts | Own quizzes only | Own quizzes only | Own quizzes only |
| Approve / reject, manage subjects, view users | No | No | Yes |

## 10. Security measures (implemented)
- Passwords hashed with Werkzeug (scrypt with salt)
- Parameterised SQL queries everywhere (`%s` placeholders)
- Server-side validation of all form input
- Role checks with `login_required` and `admin_required`
- Session cookie: HttpOnly and SameSite=Lax
- Upload checks: extension, PDF signature, 20 MB limit, random filenames
- Redirects only to paths on our own site (prevents open redirects)
- Jinja2 escapes all output, including AI answers (prevents XSS)
- AI output validated before saving (quizzes)
- Quiz scores calculated on the server; correct answers never sent before submission
- Secrets (database, Gemini key) in `.env`, listed in `.gitignore`

Planned for Phase 10: CSRF tokens, logout via POST, friendly error pages.

## 11. Configuration

**.env variables:** `FLASK_SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`,
`DB_NAME`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`

**config.py settings:** `UPLOAD_FOLDER` (uploads/), `MAX_CONTENT_LENGTH` (20 MB)

**ai_service.py settings:** `MAX_TEXT_CHARACTERS` (40,000), `TIMEOUT_SECONDS` (60),
`MAX_ATTEMPTS_PER_MODEL` (2), `RETRY_WAIT_SECONDS` (3), quiz: request 10, minimum 8