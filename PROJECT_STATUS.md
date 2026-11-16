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

## In progress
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