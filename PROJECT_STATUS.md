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