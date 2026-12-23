# StudyMate — System Architecture

## 1. Overview
StudyMate is a server-rendered web application using a three-layer architecture,
plus an external AI service:

    Browser (HTML / CSS / Bootstrap / a little JavaScript, KaTeX for maths)
            ↓  HTTP request
    Flask backend (Python)  — routing, validation, sessions, permissions, file handling
            ↓  SQL (PyMySQL)                 ↓  HTTPS (google-genai)
    MySQL database                    Google Gemini API (external AI model)
            +
    uploads/ folder          — uploaded PDF files (stored on disk, not in the database)

Flask builds each page from Jinja2 templates and sends complete HTML to the browser.
There is no separate frontend framework.

## 2. AI flow (Phase 8, updated after the mentor reviews and in Phase 11)

    Student clicks an AI button (POST, with CSRF token)
       ↓
    routes/ai.py              — 1. checks login and that the user can see the material
                                2. material must be APPROVED (admins: any material)
       ↓
    services/pdf_service.py   — 3. prepare_for_ai(): copies the first 30 pages into a new,
                                   smaller PDF in memory (pypdf).
                                   Over 15 MB (e.g. big scans)? → plain text instead
                                   (capped at 50,000 characters).
                                   Unreadable PDF → friendly message, request NOT counted
       ↓
    utils/ai_limits.py        — 4. try_use_ai_request(): checks AND counts the request in one
                                   atomic UPDATE (20 per student per day; admins unlimited)
       ↓
    services/ai_service.py    — builds the prompt (services/prompts.py) with the PDF attached
                                (or the text: max 40,000 characters, triple quotes removed),
                                calls Gemini, retries / uses the backup model,
                                converts errors to friendly messages
       ↓
    Google Gemini API         — reads the PDF's text, tables, equations, diagrams and scanned pages
       ↓
    services/ai_service.py    — quizzes: checks the reply is a JSON list, validates every
                                question, removes duplicates (at least 8 needed)
       ↓
    routes/ai.py              — saves (shared summary / personal summary / quiz) or shows (answer)
       ↓
    services/formatting.py    — AI text turned into SAFE HTML (the `ai_format` template filter)
       ↓
    Browser                   — KaTeX draws maths and chemistry

StudyMate does NOT train an AI model. It integrates an existing model through an API.

## 3. Showing AI answers safely (Phase 11, Review 3)

AI text is **untrusted**: it can be influenced by whatever is written in the PDF.
`services/formatting.py` turns it into safe HTML in this order:

    AI text
      1. take out code (``` blocks and `inline code`)   → $ in PHP/shell code is not maths   (N6)
      2. take out maths ($…$, $$…$$, \(…\), \[…\])       → Markdown can't turn x_n into italics
      3. escape & and <                                 → HTML written by the AI is shown as text (N5)
      4. Markdown → HTML (bold, lists, headings, tables, line breaks)
      5. nh3.clean(): only allowed tags (p, strong, ul, table, code …), NO attributes at all
      6. put the maths back (escaped) inside <span class="math-inline"> / "math-display"
      7. put the code back (escaped) inside <pre><code> / <code>
      → returned as Markup, so Jinja2 doesn't escape it a second time

- Each placeholder contains a random token made for that call (`secrets.token_hex`),
  so text inside a material can't pretend to be a placeholder.
- In the browser, `static/js/math.js` runs KaTeX's auto-render on `.math-content` elements.
  The **mhchem** add-on draws chemistry written as `\ce{...}`.
- KaTeX runs with its default `trust: false`, so maths commands that could add links or HTML are refused.

## 4. Folder structure

    StudyMate/
    ├── app.py               # Creates the Flask app, CSRF, security headers, Blueprints, error pages, template filters
    ├── config.py            # Reads settings from .env; refuses to start with a weak or placeholder secret key
    ├── db.py                # get_connection(), fetch_all(), fetch_one(), run_change() (returns rows changed)
    ├── create_admin.py      # One-time terminal script to create an admin
    ├── check_ai.py          # One-time script to test the Gemini setup
    ├── routes/
    │   ├── auth.py          # Register, login (with attempt limit), logout (Blueprint "auth")
    │   ├── student.py       # Dashboard, subjects, bookmarks (Blueprint "student")
    │   ├── materials.py     # Upload, browse/search, view, download, delete (Blueprint "materials")
    │   ├── admin.py         # Admin dashboard, approvals, users, subjects (Blueprint "admin")
    │   ├── ai.py            # Shared summary, personal summary, quiz generation, Ask My Notes (Blueprint "ai")
    │   └── quizzes.py       # Take quizzes, results, history (Blueprint "quizzes")
    ├── services/
    │   ├── pdf_service.py   # prepare_for_ai() (first 30 pages as a PDF) and extract_text() (fallback)
    │   ├── ai_service.py    # The only module that talks to Gemini
    │   ├── prompts.py       # All AI prompts, including formatting rules
    │   └── formatting.py    # AI text → safe HTML (Markdown, nh3, maths, code)
    ├── utils/
    │   ├── auth_helpers.py  # login_required, admin_required (re-check the database every request)
    │   ├── ai_limits.py     # Daily AI limit per student (atomic check-and-count)
    │   ├── url_helpers.py   # Safe "go back" redirects (only pages on our own site)
    │   ├── file_helpers.py  # PDF checks, random filenames
    │   ├── quiz_code.py     # Turns a quiz id into a short code like QZ-DUCV
    │   └── calendar_helpers.py  # Builds the month calendar for the dashboards (UI redesign)
    ├── templates/
    │   ├── base.html        # Shared layout: top bar, sidebar (slide-in menu on phones), flash messages
    │   ├── index.html       # Home page
    │   ├── dashboard.html   # Student dashboard (progress, recent results)
    │   ├── bookmarks.html   # Student's bookmarks
    │   ├── error.html       # Friendly 403 / 404 / 405 / 500 pages
    │   ├── partials/        # material_card.html, subject_card.html, status_badge.html, maths.html (KaTeX),
    │   │                    # calendar.html, scene_banner.html (forest banner)
    │   ├── subjects/        # list.html, detail.html
    │   ├── materials/       # list.html, upload.html, detail.html, mine.html
    │   ├── quizzes/         # mine.html, take.html, result.html
    │   ├── auth/            # login.html, register.html
    │   └── admin/           # dashboard, materials, users, subjects, subject_form
    ├── static/
    │   ├── css/style.css    # Cozy green theme, welcome page skies, AI answers, calendar
    │   ├── js/app.js        # Small helpers (password toggle, form validation, sky switch, Ollie's tips)
    │   ├── js/math.js       # Starts KaTeX on AI answers and quiz questions
    │   └── img/             # ollie.svg (mascot and browser tab icon)
    ├── uploads/             # Uploaded PDFs, random names (NOT committed)
    ├── database/
    │   ├── schema.sql       # Table definitions (9 tables) — for a NEW database
    │   ├── upgrade.sql      # Brings an older database up to date (Review 2, N4)
    │   └── seed.sql         # Sample data
    ├── tests/
    │   ├── conftest.py               # Test setup: separate studymate_test database, test data
    │   ├── test_studymate.py         # Login, permissions, quiz scoring, malformed AI reply
    │   ├── test_formatting.py        # Safe HTML, maths, chemistry, code
    │   ├── test_ai_material.py       # 30-page limit, PDF attached, text fallback
    │   ├── test_personal_summaries.py
    │   ├── test_login_lock.py
    │   ├── test_ai_limit.py
    │   └── test_calendar.py          # Calendar helper (UI redesign)
    ├── pytest.ini           # pytest settings
    ├── .github/workflows/tests.yml   # GitHub Actions: runs the tests on every push
    ├── .env                 # Secrets (NOT committed)
    ├── .env.example         # Variable names only (no real values)
    └── requirements.txt     # Python packages, with pinned versions

## 5. Blueprints and routes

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
| ai | `/ai/materials/<id>/summary` | Generate / regenerate the shared summary | Approved material (first summary: anyone; replace: uploader or admin); daily limit |
| ai | `/ai/materials/<id>/my-summary` | Generate / regenerate your own private summary | Approved material; daily limit |
| ai | `/ai/materials/<id>/quiz` | Generate a private quiz | Approved material; daily limit |
| ai | `/ai/materials/<id>/ask` | Ask My Notes | Approved material; daily limit |
| quizzes | `/quizzes/` | My quizzes (attempts, best score) | Logged in (own quizzes) |
| quizzes | `/quizzes/<id>` | Take quiz + attempt history | Quiz owner only |
| quizzes | `/quizzes/<id>/submit` | Mark answers, save attempt | Quiz owner only |
| quizzes | `/quizzes/<id>/result` | Score and answer review | Quiz owner only |

All routes that change data or call the AI use **POST** and need a CSRF token.

## 6. Key design decisions

| Decision | Reason |
|----------|--------|
| Flask (not Django) | Small and simple; easier to understand and explain |
| Raw SQL with PyMySQL (no ORM) | Shows real SQL clearly; parameterised queries prevent SQL injection |
| Database helpers in `db.py` | One place for connections and queries |
| Blueprints (`routes/`) | Each module has its own routes file, with one clear job |
| Service layer (`services/`) | AI, PDF and formatting logic separate from web routes; provider can be changed in one file |
| Prompts in one file | Easy to read and improve (prompt engineering) |
| Model names in `.env` | Google renames/retires models; change without editing code |
| Lite Gemini models + backup | Full models were often overloaded on the free tier |
| Send the PDF itself (first 30 pages) | Text extraction loses equations, tables, diagrams and scanned pages |
| 30-page and 15 MB limits, text fallback | Every page uses free quota; big scans would be slow or rejected |
| Shared summary saved in the database | One AI call per material; faster; saves quota |
| Personal summaries in their own table | Every student can get their own version without replacing the shared one |
| Markdown + nh3 allow-list | Tables and steps are readable, but the AI can never add scripts or links |
| Maths drawn by KaTeX in the browser | No extra Python dependency; formulas look like a textbook |
| Quiz questions validated + transaction | AI output can be wrong; no half-saved quizzes |
| Server-side quiz scoring | Students cannot fake answers or scores |
| Post/Redirect/Get for quiz submission | Refreshing results never saves a duplicate attempt |
| Only scores stored per attempt | Avoids an extra table; review shown right after submitting |
| No vector database / embeddings | Questions are about one material that fits in one request |
| Secrets in `.env` | API keys and passwords never appear in source code or GitHub |
| App refuses a weak or placeholder secret key | A known or short key would let anyone forge an admin session cookie |
| Login status re-checked in the database every request | Deactivating a user or changing their role works immediately, not at next login |
| PDFs on disk, details in MySQL | Databases are not meant for large files |
| `uploads/` outside `static/` | Files are served only through routes that check permissions |
| Random UUID filenames | Prevents path tricks and overwriting files |
| Admin approval for student uploads | Keeps shared content appropriate |
| AI only on approved materials | Unchecked material is not processed by AI |
| Daily AI limit in its own table | One student can't use up the free Gemini quota for everyone |
| Atomic `UPDATE ... WHERE` for limits | Two requests at the same moment can't both slip past a limit (race condition) |
| `ON DELETE SET NULL` for quizzes | Deleting a material keeps students' quiz history and scores |
| Account lock after 5 failed logins | Makes password guessing impractical |
| One safe redirect helper | One tested place that blocks open redirects, instead of three copies |
| Separate test database + mocked AI | Tests never touch real data or call Gemini |
| `upgrade.sql` separate from `schema.sql` | `schema.sql` drops tables; existing databases need ALTERs instead |
| Theme in CSS variables | One file re-themes every page; Bootstrap reads its colours from variables too |
| Sky choice in `localStorage` | Only a display preference, so it stays in the browser, not the database |
| Calendar from existing tables | Quiz and upload dates are already stored; no new table needed |
| `?month=YYYY-MM` for the calendar | Works without JavaScript; the server validates the value |
| Banner and calendar as partials | Written once, used on both dashboards |

## 7. Authentication flow (Phase 4, updated after the mentor reviews)

    Registration: form → validate → check email unused → hash password
                  → INSERT user (role = student) → login page

    Login: form → find user by email
           → not found → "Invalid email or password"
           → count this attempt with ONE atomic UPDATE (register_login_attempt):
               already locked → nothing changes → "Too many failed attempts…" (password not checked)
               otherwise      → failed_logins + 1; on the 5th, locked_until = NOW() + 15 minutes
           → check_password_hash
               wrong → locked now? "Too many failed attempts…" : "Invalid email or password"
               right → is_active? (no → "deactivated") → reset failed_logins and locked_until
           → session.clear() → store user_id, full_name, role
           → admin → /admin/   |   student → /dashboard

    Every protected page: login_required / admin_required
           → user still exists and is_active? (read from the database)
               no  → session.clear() → login page
               yes → role from the database (admin_required) → page

    Logout: POST with CSRF token → session.clear() → home page

## 8. Material upload, approval and delete flow (Phases 6–7)

    Upload → validate title/subject → check .pdf + %PDF- signature
           → save uploads/<uuid>.pdf → INSERT (admin: approved, student: pending)
           → (if the INSERT fails, the saved file is deleted)
           (the upload page tells students that AI features send the first 30 pages to Google — N8)

    Admin → Approve → visible to all   |   Reject → visible to uploader and admins only

    Delete (uploader or admin)
           → load with the same check as viewing (hidden material → 404)
           → DELETE row: bookmarks and personal summaries removed (CASCADE),
                         quizzes and scores KEPT, material_id set to NULL (SET NULL)
           → delete file

## 9. Quiz flow (Phases 8–9)

    Generate quiz (AI) → 10 questions requested in JSON → reply must contain a questions list
                       → each question validated, duplicates removed (at least 8 kept)
                       → quiz + questions saved in one transaction
                       → /quizzes/<id> (take quiz, no answers shown; maths drawn by KaTeX)

    Submit (POST) → server compares answers with correct_option → score
                  → INSERT INTO quiz_attempts → chosen answers kept in session
                  → redirect → /quizzes/<id>/result (score + review)   [Post/Redirect/Get]

    Progress → COUNT / AVG / MAX over quiz_attempts joined with quizzes (user_id)
             → dashboard, My quizzes, attempt history
             (LEFT JOIN materials, so quizzes from deleted materials still count)

## 10. Summaries (Phase 8, personal summaries added in Phase 11)

    Material page, summary card:
      no shared summary yet            → anyone who can use AI on it: "Generate summary" (shared)
      shared summary + uploader/admin  → "Regenerate summary" (replaces the shared one)
      shared summary + anyone else     → "Generate my own summary" → personal_summaries
                                         (INSERT … ON DUPLICATE KEY UPDATE: one row per student)

    Shown: your personal summary if you have one (shared one folded under "Show the shared summary"),
           otherwise the shared summary.

## 11. Permissions

| Action | Student (own material) | Student (other's material) | Admin |
|--------|------------------------|----------------------------|-------|
| See approved material | Yes | Yes | Yes |
| See pending / rejected material | Yes | No (404) | Yes |
| Bookmark | Approved only | Approved only | Approved only |
| Delete material | Yes | No (approved: 403, hidden: 404) | Yes |
| First shared AI summary | Approved only | Approved only | Any material |
| Regenerate shared AI summary | Approved only | No | Any material |
| Own private summary | Approved only | Approved only | Any material |
| Generate quiz / Ask My Notes | Approved only | Approved only | Any material |
| AI requests per day | 20 | 20 | Unlimited |
| Take a quiz / see its attempts | Own quizzes only | Own quizzes only | Own quizzes only |
| Approve / reject, manage subjects, view users | No | No | Yes |

## 12. Security measures (implemented)
- Passwords hashed with Werkzeug (scrypt with salt)
- Account locked for 15 minutes after 5 wrong passwords in a row; attempts counted with one
  atomic UPDATE, so parallel requests can't get extra tries (N3)
- App refuses to start if `FLASK_SECRET_KEY` is missing, a known example/placeholder, or shorter than 32 characters (S1, N1)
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
- Jinja2 escapes all normal output; AI answers go through `services/formatting.py`
  (raw HTML escaped, nh3 allow-list with no attributes, maths and code escaped) — prevents XSS
- AI: only on approved materials, daily limit per student (atomic, N2), PDF limited to 30 pages,
  triple quotes removed in text mode and the AI told to treat material as data (prompt injection)
- AI output validated before saving (quizzes); malformed replies give a friendly message, not a crash
- Privacy notice: students are told that AI features send the first 30 pages to Google Gemini (N8)
- Quiz scores calculated on the server; correct answers never sent before submission
- Friendly error pages for 403, 404, 405 and 500
- Secrets (database, Gemini key) in `.env`, listed in `.gitignore`

## 13. Configuration

**.env variables:** `FLASK_SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`,
`DB_NAME`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`

**config.py settings:** `UPLOAD_FOLDER` (uploads/), `MAX_CONTENT_LENGTH` (20 MB)

**pdf_service.py:** `MAX_PDF_CHARACTERS` (50,000), `MAX_AI_PAGES` (30), `MAX_AI_PDF_BYTES` (15 MB;
Google allows up to 50 MB for an attached PDF, we stay lower on purpose)

**ai_service.py:** `MAX_TEXT_CHARACTERS` (40,000), `TIMEOUT_SECONDS` (90),
`MAX_ATTEMPTS_PER_MODEL` (2), `RETRY_WAIT_SECONDS` (3), quiz: request 10, minimum 8

**formatting.py:** `ALLOWED_TAGS` (the only HTML tags AI answers may contain)

**ai_limits.py:** `DAILY_AI_LIMIT` (20 per student; admins unlimited)

**auth.py:** `MAX_FAILED_LOGINS` (5), `LOCK_MINUTES` (15)

**templates/partials/maths.html:** KaTeX 0.16 + mhchem + auto-render, loaded from the jsDelivr CDN

## 14. UI theme and welcome page (UI redesign)

- **Theme:** colours are CSS variables in `static/css/style.css` (`--sm-green`, `--sm-cream`, …).
  Bootstrap's own variables (`--bs-primary`, …) point at them, so all components follow.
  Fonts: Fredoka (headings) and Nunito (text) from Google Fonts.
- **Sky switch:** the welcome page's `<body>` has the class `sky-day`, `sky-sunset` or `sky-night`.
  Each class sets a few colour variables (`--sky-top`, `--hill-back`, …) used by the scene.
  `app.js` swaps the class and saves the choice in `localStorage` (wrapped in try/catch).
- **Ollie:** `static/img/ollie.svg`, shown in a real `<button>`; clicking shows the next study tip
  in a speech bubble (`aria-live`, so screen readers read it).
- **Calendars:** `utils/calendar_helpers.py` (`parse_month`, `build_month`, using Python's
  `calendar` module) + `templates/partials/calendar.html`. Student: days a quiz was taken.
  Admin: days materials were uploaded.
- All animations stop when the user turns on "Reduce motion".

## 15. Testing and continuous integration

- **pytest** tests in `tests/` (27 tests, 7 files) run against a separate `studymate_test` database,
  which is rebuilt from `schema.sql` before every test. A safety check refuses any database whose
  name doesn't end in `_test`.
- Flask's test client acts as the browser; CSRF is switched off in tests only.
- Gemini is never called in tests: `unittest.mock.patch` replaces the AI call with a fake reply.
- **GitHub Actions** (`.github/workflows/tests.yml`) starts a MySQL server, installs `requirements.txt`
  and runs `pytest` on every push and pull request.

See `testing.md` for the list of tests.
