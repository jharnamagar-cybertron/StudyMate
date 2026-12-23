# StudyMate — System Architecture

## 1. Overview
StudyMate is a server-rendered web application using a three-layer architecture,
plus an external AI service:

    Browser (HTML / CSS / Bootstrap / a little JavaScript)
            ↓  HTTP request
    Flask backend (Python)  — routing, validation, sessions, permissions, file handling
            ↓  SQL (PyMySQL)                 ↓  HTTPS (google-genai)
    MySQL database                    Google Gemini API (external AI model)
            +
    uploads/ folder          — uploaded PDF files (stored on disk, not in the database)

Flask builds each page from Jinja2 templates and sends complete HTML to the browser.
There is no separate frontend framework.

## 2. AI flow (Phase 8, hardened after review issue #1)

    Student clicks an AI button (POST, with CSRF token)
       ↓
    routes/ai.py              — 1. checks login and that the user can see the material
                                2. material must be APPROVED (admins: any material)
       ↓
    services/pdf_service.py   — 3. reads the PDF's text (pypdf), stops at 50,000 characters
       ↓
    utils/ai_limits.py        — 4. daily limit: 20 AI requests per student (admins unlimited),
                                   then the request is counted in ai_usage
       ↓
    services/ai_service.py    — limits text to 40,000 characters, removes triple quotes
                                (prompt injection), builds the prompt (services/prompts.py),
                                calls Gemini, retries / uses the backup model,
                                converts errors to friendly messages
       ↓
    Google Gemini API
       ↓
    services/ai_service.py    — quizzes: checks the reply is a JSON list, validates every
                                question, removes duplicates (at least 8 needed)
       ↓
    routes/ai.py              — saves (summary / quiz) or shows (answer)
       ↓
    Browser

StudyMate does NOT train an AI model. It integrates an existing model through an API.

## 3. Folder structure

    StudyMate/
    ├── app.py               # Creates the Flask app, CSRF, security headers, Blueprints, error pages
    ├── config.py            # Reads settings from .env; refuses to start with a weak secret key
    ├── db.py                # get_connection(), fetch_all(), fetch_one(), run_change()
    ├── create_admin.py      # One-time terminal script to create an admin
    ├── check_ai.py          # One-time script to test the Gemini setup
    ├── routes/
    │   ├── auth.py          # Register, login (with attempt limit), logout (Blueprint "auth")
    │   ├── student.py       # Dashboard, subjects, bookmarks (Blueprint "student")
    │   ├── materials.py     # Upload, browse/search, view, download, delete (Blueprint "materials")
    │   ├── admin.py         # Admin dashboard, approvals, users, subjects (Blueprint "admin")
    │   ├── ai.py            # Summary, quiz generation, Ask My Notes (Blueprint "ai")
    │   └── quizzes.py       # Take quizzes, results, history (Blueprint "quizzes")
    ├── services/
    │   ├── pdf_service.py   # Extract text from PDFs (capped at 50,000 characters)
    │   ├── ai_service.py    # The only module that talks to Gemini
    │   └── prompts.py       # All AI prompts
    ├── utils/
    │   ├── auth_helpers.py  # login_required, admin_required (re-check the database every request)
    │   ├── ai_limits.py     # Daily AI limit per student
    │   ├── url_helpers.py   # Safe "go back" redirects (only pages on our own site)
    │   ├── file_helpers.py  # PDF checks, random filenames
    │   └── quiz_code.py     # Turns a quiz id into a short code like QZ-DUCV
    ├── templates/
    │   ├── base.html        # Shared layout: top bar, sidebar (slide-in menu on phones), flash messages
    │   ├── index.html       # Home page
    │   ├── dashboard.html   # Student dashboard (progress, recent results)
    │   ├── bookmarks.html   # Student's bookmarks
    │   ├── error.html       # Friendly 403 / 404 / 405 / 500 pages
    │   ├── partials/        # material_card.html, subject_card.html, status_badge.html
    │   ├── subjects/        # list.html, detail.html
    │   ├── materials/       # list.html, upload.html, detail.html, mine.html
    │   ├── quizzes/         # mine.html, take.html, result.html
    │   ├── auth/            # login.html, register.html
    │   └── admin/           # dashboard, materials, users, subjects, subject_form
    ├── static/
    │   ├── css/style.css    # Pink theme
    │   ├── js/app.js        # Small helpers (password toggle, form validation)
    │   └── img/             # studymate-logo.svg
    ├── uploads/             # Uploaded PDFs, random names (NOT committed)
    ├── database/
    │   ├── schema.sql       # Table definitions (8 tables)
    │   └── seed.sql         # Sample data
    ├── tests/
    │   ├── conftest.py      # Test setup: separate studymate_test database, test data
    │   └── test_studymate.py
    ├── pytest.ini           # pytest settings
    ├── .github/workflows/tests.yml   # GitHub Actions: runs the tests on every push
    ├── .env                 # Secrets (NOT committed)
    ├── .env.example         # Variable names only (no real values)
    └── requirements.txt     # Python packages, with pinned versions

## 4. Blueprints and routes

| Blueprint | URL | Purpose | Access |
|-----------|-----|---------|--------|
| (app) | `/` | Home page | Everyone |
| auth | `/register`, `/login` | Accounts and sessions | Everyone |
| auth | `/logout` (POST) | Log out | Logged in |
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
| ai | `/ai/materials/<id>/summary` | Generate / regenerate summary | Approved material (regenerate: uploader or admin); daily limit |
| ai | `/ai/materials/<id>/quiz` | Generate a private quiz | Approved material; daily limit |
| ai | `/ai/materials/<id>/ask` | Ask My Notes | Approved material; daily limit |
| quizzes | `/quizzes/` | My quizzes (attempts, best score) | Logged in (own quizzes) |
| quizzes | `/quizzes/<id>` | Take quiz + attempt history | Quiz owner only |
| quizzes | `/quizzes/<id>/submit` | Mark answers, save attempt | Quiz owner only |
| quizzes | `/quizzes/<id>/result` | Score and answer review | Quiz owner only |

All routes that change data or call the AI use **POST** and need a CSRF token.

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
| App refuses a weak secret key | A known or short key would let anyone forge an admin session cookie |
| Login status re-checked in the database every request | Deactivating a user or changing their role works immediately, not at next login |
| PDFs on disk, details in MySQL | Databases are not meant for large files |
| `uploads/` outside `static/` | Files are served only through routes that check permissions |
| Random UUID filenames | Prevents path tricks and overwriting files |
| Admin approval for student uploads | Keeps shared content appropriate |
| AI only on approved materials | Unchecked material is not processed by AI |
| Daily AI limit in its own table | One student can't use up the free Gemini quota for everyone |
| `ON DELETE SET NULL` for quizzes | Deleting a material keeps students' quiz history and scores |
| Account lock after 5 failed logins | Makes password guessing impractical |
| One safe redirect helper | One tested place that blocks open redirects, instead of three copies |
| Separate test database + mocked AI | Tests never touch real data or call Gemini |

## 6. Authentication flow (Phase 4, updated after review issue #1)

    Registration: form → validate → check email unused → hash password
                  → INSERT user (role = student) → login page

    Login: form → find user
           → account locked? → refuse (password not even checked)
           → check_password_hash
               wrong → failed_logins + 1 (5th time: lock for 15 minutes) → "Invalid email or password"
               right → check is_active → reset failed_logins
           → session.clear() → store user_id, full_name, role
           → admin → /admin/   |   student → /dashboard

    Every protected page: login_required / admin_required
           → user still exists and is_active? (read from the database)
               no  → session.clear() → login page
               yes → role from the database (admin_required) → page

    Logout: POST with CSRF token → session.clear() → home page

## 7. Material upload, approval and delete flow (Phases 6–7)

    Upload → validate title/subject → check .pdf + %PDF- signature
           → save uploads/<uuid>.pdf → INSERT (admin: approved, student: pending)
           → (if the INSERT fails, the saved file is deleted)

    Admin → Approve → visible to all   |   Reject → visible to uploader and admins only

    Delete (uploader or admin)
           → load with the same check as viewing (hidden material → 404)
           → DELETE row: bookmarks removed (CASCADE),
                         quizzes and scores KEPT, material_id set to NULL (SET NULL)
           → delete file

## 8. Quiz flow (Phases 8–9)

    Generate quiz (AI) → 10 questions requested in JSON → reply must contain a questions list
                       → each question validated, duplicates removed (at least 8 kept)
                       → quiz + questions saved in one transaction
                       → /quizzes/<id> (take quiz, no answers shown)

    Submit (POST) → server compares answers with correct_option → score
                  → INSERT INTO quiz_attempts → chosen answers kept in session
                  → redirect → /quizzes/<id>/result (score + review)   [Post/Redirect/Get]

    Progress → COUNT / AVG / MAX over quiz_attempts joined with quizzes (user_id)
             → dashboard, My quizzes, attempt history
             (LEFT JOIN materials, so quizzes from deleted materials still count)

## 9. Permissions

| Action | Student (own material) | Student (other's material) | Admin |
|--------|------------------------|----------------------------|-------|
| See approved material | Yes | Yes | Yes |
| See pending / rejected material | Yes | No (404) | Yes |
| Bookmark | Approved only | Approved only | Approved only |
| Delete material | Yes | No (approved: 403, hidden: 404) | Yes |
| First AI summary | Approved only | Approved only | Any material |
| Regenerate AI summary | Approved only | No | Any material |
| Generate quiz / Ask My Notes | Approved only | Approved only | Any material |
| AI requests per day | 20 | 20 | Unlimited |
| Take a quiz / see its attempts | Own quizzes only | Own quizzes only | Own quizzes only |
| Approve / reject, manage subjects, view users | No | No | Yes |

## 10. Security measures (implemented)
- Passwords hashed with Werkzeug (scrypt with salt)
- Account locked for 15 minutes after 5 wrong passwords in a row
- App refuses to start if `FLASK_SECRET_KEY` is missing, an example value, or shorter than 32 characters
- Login status and role re-checked in the database on every protected request
- Parameterised SQL queries everywhere (`%s` placeholders); `LIKE` search text escaped
- Server-side validation of all form input
- Role checks with `login_required` and `admin_required`
- CSRF tokens on every POST form (Flask-WTF `CSRFProtect`); logout is POST only
- Session cookie: HttpOnly and SameSite=Lax
- Security headers: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`
- Upload checks: extension, PDF signature, 20 MB limit, random filenames
- Redirects only to paths on our own site, through one helper (`utils/url_helpers.py`) that also blocks `/\` and hidden-character tricks
- Hidden materials return 404 (not 403), so nobody can tell they exist
- Jinja2 escapes all output, including AI answers (prevents XSS)
- AI: only on approved materials, daily limit per student, PDF text capped, triple quotes removed and the AI told to treat material as data (prompt injection)
- AI output validated before saving (quizzes); malformed replies give a friendly message, not a crash
- Quiz scores calculated on the server; correct answers never sent before submission
- Friendly error pages for 403, 404, 405 and 500
- Secrets (database, Gemini key) in `.env`, listed in `.gitignore`

## 11. Configuration

**.env variables:** `FLASK_SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`,
`DB_NAME`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`

**config.py settings:** `UPLOAD_FOLDER` (uploads/), `MAX_CONTENT_LENGTH` (20 MB)

**pdf_service.py:** `MAX_PDF_CHARACTERS` (50,000)

**ai_service.py:** `MAX_TEXT_CHARACTERS` (40,000), `TIMEOUT_SECONDS` (60),
`MAX_ATTEMPTS_PER_MODEL` (2), `RETRY_WAIT_SECONDS` (3), quiz: request 10, minimum 8

**ai_limits.py:** `DAILY_AI_LIMIT` (20 per student; admins unlimited)

**auth.py:** `MAX_FAILED_LOGINS` (5), `LOCK_MINUTES` (15)

## 12. Testing and continuous integration

- **pytest** tests in `tests/` run against a separate `studymate_test` database, which is rebuilt from `schema.sql` before every test. A safety check refuses any database whose name doesn't end in `_test`.
- Flask's test client acts as the browser; CSRF is switched off in tests only.
- Gemini is never called in tests: `unittest.mock.patch` replaces the AI call with a fake reply.
- **GitHub Actions** (`.github/workflows/tests.yml`) starts a MySQL server, installs `requirements.txt` and runs `pytest` on every push and pull request.

See `testing.md` for the list of tests.
