# StudyMate — Project Status

## Completed

### Phase 1 — Environment (2026-11-05)
- Python 3.14.10, MySQL 9.7.4 LTS, Git 2.50.1, VS Code with Python extension
- GitHub account created (repository will be private)
- Gemini API key created (free tier)
- Testing: all tools verified from Terminal; MySQL root login works
- Known issues: none

### Phase 2 — Project foundation (2026-11-16)
- Files: app.py, config.py, .env (not committed), .env.example, .gitignore,
  templates/base.html, templates/index.html, static/css/style.css, README.md
- Flask app loads settings from .env via config.py
- Base template with Bootstrap 5 (CDN); home page renders
- App refuses to start if FLASK_SECRET_KEY is missing
- Runs on port 5001 (port 5000 conflicts with macOS AirPlay Receiver)
- Testing: home page 200, style.css 200, Bootstrap loads, missing-key test passes
- Known issues: no favicon (harmless 404)

### Phase 3 — Database (2026-11-16)
- Files: database/schema.sql, database/seed.sql, db.py; requirements.txt updated
- MySQL database `studymate` (utf8mb4) with dedicated user `studymate_user`
  (access limited to this database — least privilege)
- 7 tables: users, subjects, materials, bookmarks, quizzes, quiz_questions, quiz_attempts
- Constraints: primary/foreign keys, UNIQUE (email, subject name, stored filename),
  composite PK on bookmarks, CHECK on quiz scores, CASCADE/RESTRICT delete rules
- Seed data: 5 subjects
- Packages added: PyMySQL, cryptography (needed for MySQL 9 authentication)
- Testing: 7 tables created; 5 subjects inserted; duplicate subject rejected (1062);
  invalid foreign key rejected (1452); Flask read subjects through db.py
- Known issues: none

## Phase 4 — Authentication ✅ Completed

**Date completed:** 2026-11-16

**Files changed**
- New: `routes/auth.py`, `utils/auth_helpers.py`, `create_admin.py`
- New: `templates/auth/register.html`, `templates/auth/login.html`
- New: `templates/dashboard.html`, `templates/admin/dashboard.html` (placeholders)
- Modified: `app.py` (auth Blueprint, session cookie settings, dashboard routes)
- Modified: `templates/base.html` (navbar login state, flash messages)

**Implementation details**
- Student registration with server-side validation (required fields, email format, min 8-char password, matching confirmation, duplicate email check)
- Passwords hashed with Werkzeug `generate_password_hash` (scrypt + salt); verified with `check_password_hash`
- Flask sessions store `user_id`, `full_name`, `role`; session cleared on login and logout
- Roles: everyone who registers is a `student`; admins are created only with `create_admin.py`
- `login_required` and `admin_required` protect pages; admins visiting `/dashboard` are redirected to `/admin`
- Deactivated accounts (`is_active = 0`) cannot log in
- Same error message for wrong email and wrong password
- Parameterised SQL (`%s`) on all queries
- Session cookie: HttpOnly, SameSite=Lax

**Known issues / later work**
- No CSRF tokens yet (planned for Phase 10)
- Logout uses a GET link (to review in Phase 10)
- Dashboards are placeholders (Phase 5 and Phase 7)

**Testing status:** Manually tested — all 11 checklist items passed.
## Phase 5 — Student Dashboard ✅ Completed

**Date completed:** 2026-11-16

**Files changed**
- New: `routes/student.py` (Blueprint "student")
- New: `templates/partials/material_card.html`, `templates/subjects/list.html`,
  `templates/subjects/detail.html`, `templates/bookmarks.html`
- Rewritten: `templates/dashboard.html`
- Modified: `app.py` (dashboard route moved to `routes/student.py`; student Blueprint registered)
- Modified: `templates/base.html` (Subjects and Bookmarks links), `routes/auth.py`,
  `utils/auth_helpers.py` (`url_for("student.dashboard")`)

**Implementation details**
- Dashboard: welcome message, quiz progress (quizzes taken, average score),
  subject cards with approved-material counts, 5 most recent approved materials, 5 latest bookmarks
- `/subjects` and `/subjects/<id>` (404 for unknown subjects)
- `/bookmarks` page; add/remove bookmark through POST forms
- Only `approved` materials are shown or can be bookmarked
- The student's ID always comes from the session, so bookmarks are private
- After a bookmark action, the user returns to the same page (only internal paths allowed)
- Admins opening `/dashboard` are redirected to `/admin`
- No database changes

**Known issues / later work**
- Material view and download links are added in Phase 6
- Quiz progress shows 0 until Phase 9
- Test materials (`stored_filename LIKE 'test-%'`) must be deleted before Phase 6

**Testing status:** Manually tested — all 11 checklist items passed.
## Phase 6 — Study Materials ✅ Completed

**Date completed:** 2026-11-16

**Files changed**
- New: `routes/materials.py` (Blueprint "materials", URL prefix /materials)
- New: `utils/file_helpers.py` (PDF checks, random filenames)
- New: `templates/materials/list.html`, `upload.html`, `detail.html`, `mine.html`
- New: `templates/partials/status_badge.html`
- Modified: `db.py` (fetch_all, fetch_one, run_change moved here from routes/student.py)
- Modified: `routes/student.py` (imports helpers from db.py)
- Modified: `config.py` (UPLOAD_FOLDER, MAX_CONTENT_LENGTH = 20 MB)
- Modified: `app.py` (materials Blueprint, 413 "file too large" handler)
- Modified: `templates/base.html` (Materials and Upload in navbar)
- Modified: `templates/partials/material_card.html` (title link + Details button)
- Modified: `.gitignore` (uploads/)

**Implementation details**
- Upload: title, subject, optional description, PDF up to 20 MB
- File checks: `.pdf` extension AND content starts with `%PDF-` (file signature)
- Files saved in `uploads/` (not `static/`) under a random UUID name;
  original filename stored only in the database
- Admin uploads approved automatically; student uploads start as pending
- Visibility: approved = all logged-in users; pending/rejected = uploader and admins only (others get 404)
- View PDF in browser, download with original filename
- Delete: uploader or admin only (others get 403); removes database row, file, and bookmarks (CASCADE)
- Browse approved materials with search (title/description) and subject filter
- My uploads page with status badges

**Known issues / later work**
- Approving/rejecting materials is done with SQL until Phase 7 (admin screens)
- Flask's development server may reset the connection for uploads over 20 MB
  instead of showing the message; the file is still rejected

**Testing status:** Manually tested — all 14 checklist items passed.
## Phase 7 — Admin ✅ Completed

**Date completed:** 2026-11-16

**Files changed**
- New: `routes/admin.py` (Blueprint "admin", URL prefix /admin)
- New: `templates/admin/materials.html`, `users.html`, `subjects.html`, `subject_form.html`
- Rewritten: `templates/admin/dashboard.html`
- Modified: `app.py` (/admin route moved to routes/admin.py; admin Blueprint registered)
- Modified: `routes/auth.py`, `routes/student.py` (`url_for("admin.dashboard")`)
- Modified: `routes/materials.py` (delete returns to the page given in `next`)
- Modified: `templates/base.html` (admin navbar links)

**Implementation details**
- Admin dashboard: counts (students, materials, pending, subjects) and the 5 oldest pending uploads with View / Approve / Reject
- Manage materials: tabs for Pending / Approved / Rejected / All with counts; Approve, Reject, Delete
- Users: read-only list with role, Active/Inactive status, upload count, join date
- Subjects: add, edit, delete; unique names; delete blocked while a subject has materials
  (app check + database ON DELETE RESTRICT)
- All admin routes protected by @admin_required; all changes use POST
- No database changes

**Decisions**
- No activate/deactivate buttons (status is shown only), to keep scope simple
- No rejection reason (would need a new database column)
- "Report a material" feature not included (outside the agreed scope)

**Known issues / later work**
- None known

**Testing status:** Manually tested — all 15 checklist items passed.
## Phase 8 — AI Integration ✅ Completed

**Date completed:** 2026-11-19

**AI provider:** Google Gemini, through its API (google-genai library). StudyMate does NOT train its own model.

**Files changed**
- New: `services/pdf_service.py` (PDF text extraction with pypdf)
- New: `services/ai_service.py` (the only module that talks to Gemini)
- New: `services/prompts.py` (all AI prompts)
- New: `routes/ai.py` (Blueprint "ai", URL prefix /ai)
- New: `templates/quizzes/view.html`, `templates/quizzes/mine.html`
- New: `check_ai.py` (one-off script to test the AI setup)
- Modified: `config.py` (GEMINI_MODEL, GEMINI_FALLBACK_MODEL)
- Modified: `routes/materials.py` (reads `summary`), `app.py` (AI Blueprint)
- Modified: `templates/materials/detail.html` (summary, quiz and Ask My Notes cards)
- Modified: `templates/base.html` ("My quizzes" in student navbar)
- Modified: `requirements.txt` (pypdf, google-genai), `.env.example`

**Features**
- **AI summary**: generated once and saved in `materials.summary`; anyone who can
  see the material can create the first summary; only uploader/admin can regenerate
- **AI quiz generation**: asks for 10 multiple-choice questions in JSON; each question
  is validated; at least 8 valid questions required; quiz + questions saved in one
  transaction; quizzes are private to their creator
- **Ask My Notes**: answers questions about the topics in one material, using the
  material as the main source plus general knowledge for terms it does not fully
  explain; unrelated questions are refused; answers are not saved

**Reliability and error handling**
- 60-second timeout; only the first 40,000 characters of a PDF are sent
- 503 "high demand": one automatic retry, then the backup model
- 429 rate limit: switches to the backup model
- Friendly messages for: missing key, no internet/timeout, rejected request,
  empty or invalid reply, scanned PDFs (no text), damaged PDFs
- Models set in .env: main `gemini-3.5-flash-lite`, backup `gemini-3.1-flash-lite`
  (lite models chosen because full models were frequently overloaded on the free tier)

**Decisions**
- No general-purpose chatbot or "study assistant" (outside approved scope)
- Question generation is part of quiz generation
- No OCR for scanned PDFs; no chunking of very large documents
- No new database tables (existing `summary`, `quizzes`, `quiz_questions` used)

**Known issues / later work**
- Free-tier Gemini models can be busy; summaries should be generated before demos
- Quiz page is a preview with answers shown; quiz taking and scoring come in Phase 9
- Planned for Phase 11 (approved): tables/formatting (Markdown + HTML cleaning) and
  Mermaid diagrams in AI answers; AI-generated images rejected (slow, unreliable)

**Testing status:** Manually tested — all checklists for 8.1–8.4 passed.
## Phase 9 — Quiz and Progress ✅ Completed

**Date completed:** 2026-11-19

**Files changed**
- New: `routes/quizzes.py` (Blueprint "quizzes", URL prefix /quizzes)
- New: `templates/quizzes/take.html`, `templates/quizzes/result.html`
- Replaced: `templates/quizzes/mine.html` (attempts, best score, Take/Retake)
- Deleted: `templates/quizzes/view.html` (preview with answers)
- Modified: `routes/ai.py` (quiz pages moved to routes/quizzes.py; quiz generation stays)
- Modified: `routes/student.py`, `templates/dashboard.html` (recent quiz results)
- Modified: `app.py`, `templates/base.html`, `templates/materials/detail.html` (links)

**Implementation details**
- Quiz interface: questions with radio buttons; correct answers never sent to the browser
- Every question must be answered (browser `required` + server check)
- Score calculated on the server from `quiz_questions.correct_option`
- Each attempt saved in `quiz_attempts` (score, total, date)
- Post/Redirect/Get: submit → save → redirect to results (refresh cannot save a duplicate)
- Results page: score, percentage, and review of every question (correct / your answer)
- Attempt history on each quiz page; My quizzes shows attempts and best score
- Dashboard: quiz attempts, average score, 5 most recent results
- Unlimited retakes; quizzes and attempts private to their owner
- No database changes

**Decisions**
- Only the score is stored per attempt; the detailed review is shown for the attempt
  just submitted (storing every answer would need an extra table)

**Known issues / later work**
- Old attempts show score only, not a full answer review

**Testing status:** Manually tested — all 11 checklist items passed.
## Phase 10 — Testing and Security 🟡 Security changes completed; full regression pass pending

**Date:** 2026-11-20

**Files changed**
- `app.py` (CSRFProtect, security headers, error handlers for CSRF, 403, 404, 405, 500)
- New: `templates/error.html` (one template for all error pages)
- `routes/auth.py` (logout is POST only)
- `templates/base.html` (logout button form)
- All templates with POST forms (hidden csrf_token field)
- `requirements.txt` (Flask-WTF)

**Implementation details**
- CSRF protection with Flask-WTF on every POST form; token valid for the whole session
  (no 1-hour expiry, so long quiz sessions still work)
- Invalid/missing token → friendly "Your form expired…" message
- Logout via POST with CSRF token; GET /logout shows a friendly 405 page
- Friendly error pages for 403, 404, 405 and 500 (no tracebacks for users)
- Security headers: X-Frame-Options DENY, X-Content-Type-Options nosniff,
  Referrer-Policy same-origin

**Decisions**
- Login rate limiting not added (would need another package); documented as a
  known limitation for production
- Manual testing checklist instead of automated pytest tests

**Known issues / later work**
- No rate limiting on login attempts
- For real deployment: HTTPS + SESSION_COOKIE_SECURE, run without debug mode

**Testing status:** Security changes tested (8 checks passed). The full 52-test
regression pass in testing.md is scheduled after Phase 11, before submission.