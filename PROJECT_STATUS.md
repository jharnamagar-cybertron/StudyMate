# StudyMate — Project Status

## Summary (2026-12-23)
- Phases 1–10 completed. Phase 11 completed: UI theme, AI answer formatting (Markdown, tables,
  maths, chemistry), sending the PDF itself to Gemini, and personal summaries.
  Mermaid diagrams (Step 3) are approved but on hold.
- UI redesign completed (4 steps): cozy green theme, new welcome page with Ollie the owl and a
  Day / Sunset / Night switch, forest banners and calendars on both dashboards.
- Mentor review 1 (GitHub issue #1, "Good, minor revision needed"): all fixes done.
- Mentor reviews 2 and 3 (comments on issue #1): all items N1–N8 fixed and committed.
- Automated tests: **27 passed** locally (`pytest -v`).
- Final manual regression pass on 2026-12-28: **all 155 recorded manual checks passed**
  (see testing.md). Remaining: check CI is green on the latest push.

---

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
- Known issues: no favicon (harmless 404) — *later fixed: the logo is used as favicon*

### Phase 3 — Database (2026-11-16)
- Files: database/schema.sql, database/seed.sql, db.py; requirements.txt updated
- MySQL database `studymate` (utf8mb4) with dedicated user `studymate_user`
  (access limited to this database — least privilege)
- 7 tables: users, subjects, materials, bookmarks, quizzes, quiz_questions, quiz_attempts
  *(now 9: `ai_usage` added after review 1, `personal_summaries` added in Phase 11)*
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
- No CSRF tokens yet (planned for Phase 10) — *done in Phase 10*
- Logout uses a GET link (to review in Phase 10) — *done in Phase 10 (POST)*
- Dashboards are placeholders (Phase 5 and Phase 7) — *done*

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
  *(Phase 11: other students can now create their own private summary)*
- **AI quiz generation**: asks for 10 multiple-choice questions in JSON; each question
  is validated; at least 8 valid questions required; quiz + questions saved in one
  transaction; quizzes are private to their creator
- **Ask My Notes**: answers questions about the topics in one material, using the
  material as the main source plus general knowledge for terms it does not fully
  explain; unrelated questions are refused; answers are not saved

**Reliability and error handling**
- 60-second timeout; only the first 40,000 characters of a PDF are sent
  *(Phase 11: timeout now 90 seconds; the PDF itself is sent, with text as the fallback)*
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
  *(Phase 11: Gemini now reads scanned pages itself when the PDF is attached)*
- No new database tables (existing `summary`, `quizzes`, `quiz_questions` used)

**Known issues / later work**
- Free-tier Gemini models can be busy; summaries should be generated before demos
- Quiz page is a preview with answers shown; quiz taking and scoring come in Phase 9
- Planned for Phase 11 (approved): tables/formatting (Markdown + HTML cleaning) and
  Mermaid diagrams in AI answers; AI-generated images rejected (slow, unreliable)
  *(formatting done in Phase 11; Mermaid on hold)*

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

## Phase 10 — Testing and Security ✅ Security changes completed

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

**Decisions (at the time)**
- Login rate limiting not added — *changed after the review: account lock added (B10)*
- Manual testing checklist instead of automated pytest tests — *changed after the review:
  pytest tests and GitHub Actions added*

**Known issues / later work**
- No rate limiting on login attempts — *resolved (B10)*
- For real deployment: HTTPS + SESSION_COOKIE_SECURE, run without debug mode

**Testing status:** Security changes tested (8 checks passed). The full regression pass
was done on 2026-12-28 and every check passed.

## Phase 11 — UI and AI answer improvements ✅ Completed (Mermaid on hold)

### UI theme (2026-12-22, commit "Phase 11: pink UI theme, logo and template updates")
- Pink theme, "Astro Scholar" logo (also used as favicon), new home page,
  top bar with search and profile menu, sidebar that becomes a slide-in menu on phones
- New: `static/js/app.js`, `static/img/studymate-logo.svg`, `templates/partials/subject_card.html`,
  `utils/quiz_code.py` (short quiz codes like QZ-DUCV)

### Step 1 — Formatted AI answers (commit `fbabbf3`)
- Problem: AI answers were plain text, so tables, steps and formulas (e.g. Newton-Raphson)
  were hard to read; subjects like maths and numerical methods were poorly served
- New: `services/formatting.py` — AI text → Markdown → HTML, cleaned with **nh3**
  (only safe tags allowed, no attributes); used in templates as the `ai_format` filter
- Maths is taken out before Markdown and drawn in the browser by **KaTeX**
  (`templates/partials/maths.html`, `static/js/math.js`)
- Prompts rewritten for a clean layout: bold step titles, calculations on their own lines,
  one table for iterations, a final **Answer:** line
- Styling for tables and maths added to `static/css/style.css`
- Packages added: `Markdown`, `nh3`

### Step 1b — Chemistry (commit `1f4caa8`)
- KaTeX **mhchem** add-on, so equations like `\ce{6CO2 + 6H2O -> C6H12O6 + 6O2}` display properly
- Maths also drawn on the quiz and result pages (fixed raw `$` signs in quiz questions)

### Step 2 — Sending the PDF itself to Gemini (commit `1c9779f`)
- Problem: text extraction loses equations, tables, diagrams and scanned pages
- `prepare_for_ai()` in `services/pdf_service.py` copies the **first 30 pages** into a new PDF
  and attaches it to the request; if that is over **15 MB**, plain text is sent instead
- Only approved materials are sent (admins may also use pending ones)
- Tested: a Biology PDF whose labels exist only inside images — Ask My Notes correctly
  named the organisms in the food chain (text extraction alone could not see them)

### Personal summaries (commit `031ec90`)
- Problem: once a shared summary existed, other students could never get a different one
- New table `personal_summaries` (one row per student per material); students can create or
  regenerate their own private summary; the shared summary stays unchanged and can still be shown
- Uploader and admins still manage the shared summary

### Step 3 — Mermaid diagrams ⏸ On hold
- Approved (flows, cycles and hierarchies in Ask My Notes only), postponed until the review fixes
  were finished. AI-drawn anatomy diagrams and graphs were rejected (unreliable).

**Testing status:** Each step tested manually in the browser; covered by automated tests
(`test_formatting.py`, `test_ai_material.py`, `test_personal_summaries.py`).

### UI redesign — cozy green theme ✅ Completed (2026-12-23)
- Designed first as a preview (canvas with welcome page versions, both dashboards and mascot
  options), then built in 4 tested steps, one commit each. No database tables changed.

| Step | What | Files |
|------|------|-------|
| 1 | Pink theme replaced by a cozy green/cream theme: CSS variables, Fredoka (headings) and Nunito (text) fonts, dark green sidebar, cream top bar, earthy subject colours | `templates/base.html`, `static/css/style.css` |
| 2 | New welcome page: outdoor scene (hills, trees, sun/moon, clouds, stars), **Day / Sunset / Night** switch remembered in `localStorage`, **Ollie** the owl mascot (AI edition) with clickable study tips; themed flash messages; Ollie as the browser tab icon | `templates/index.html`, `static/js/app.js`, `static/img/ollie.svg`, `base.html`, `style.css` |
| 3 | Student dashboard: forest banner ("Welcome back, …!") and a month **calendar** with a dot on each day a quiz was taken (‹ › change month with `?month=YYYY-MM`, validated) | `utils/calendar_helpers.py`, `routes/student.py`, `templates/dashboard.html`, `templates/partials/calendar.html`, `templates/partials/scene_banner.html`, `tests/test_calendar.py` |
| 4 | Admin dashboard: pink subject bars replaced by earthy colours, forest banner, **calendar** of upload days, 2 × 2 activity tiles, "All caught up!" message | `routes/admin.py`, `templates/admin/dashboard.html`, `style.css` |

**Decisions**
- Mascot: Ollie the owl, AI edition (holds a glowing tablet), chosen from 9 options; stays awake at night ("night owl")
- The sky choice is only a display preference, so it is stored in the browser, not the database
- Calendars read existing tables (`quiz_attempts.attempted_at`, `materials.uploaded_at`); MySQL's `CURDATE()` decides "today"
- The old `static/img/studymate-logo.svg` is no longer used

**Testing status:** Each step checked in the browser (file fingerprints matched); 3 new automated
tests for the calendar helper; **27 passed**.

---

## Mentor review fixes — GitHub issue #1 ✅ Code fixes completed

**Date:** 2026-12-22 · **Reviewed commit:** `73ab6e1` · **Verdict:** Good, minor revision needed

### Fix first
| Item | Problem | Fix | Files |
|------|---------|-----|-------|
| B1 | README couldn't set up a working app | Full setup: DB + user, schema/seed, `.env` with key generation, `create_admin.py`, example models, troubleshooting | `README.md`, `.env.example` |
| S1 | Example secret key `change-me` accepted (admin cookie forgery) | App refuses a missing, example or < 32-character key; `.env.example` key left blank | `config.py`, `.env.example` |
| S2 | Deactivated/demoted users kept access | `is_active` and `role` re-checked in the database on every protected request | `utils/auth_helpers.py` |
| B2 | Deleting a material erased students' quiz scores | `quizzes.material_id` NULL + `ON DELETE SET NULL`; `LEFT JOIN`; "Material removed" in templates | `schema.sql`, `routes/quizzes.py`, `routes/student.py`, quiz templates, `dashboard.html` |
| B3 | Malformed AI reply (`questions: null`) caused a 500 | Reply must contain a list; duplicate questions removed | `services/ai_service.py` |
| B4 | No AI limit; AI usable on unapproved material | `ai_usage` table, 20 requests/student/day (admins unlimited); AI on approved materials only | `utils/ai_limits.py`, `routes/ai.py`, `schema.sql`, `materials/detail.html` |
| B5 | PDF extraction had no cap | Stops at 50,000 characters | `services/pdf_service.py` |

### Smaller fixes
| Item | Problem | Fix | Files |
|------|---------|-----|-------|
| B6 | `next` redirect check could be bypassed (`/\evil.com`) | One shared `safe_next_url` helper using `urlparse` | `utils/url_helpers.py`, `routes/student.py`, `routes/admin.py`, `routes/materials.py` |
| B7 | Parallel bookmark requests caused a 500 | `INSERT IGNORE` | `routes/student.py` |
| B8 | Deleting someone's pending material gave 403 (revealed it exists) | Delete uses `get_viewable_material_or_404` | `routes/materials.py` |
| B9 | Searching `%` or `_` matched everything | `escape_like()` | `routes/materials.py` |
| B10 | No login attempt limit | `failed_logins`, `locked_until`; 5 failures → 15-minute lock | `routes/auth.py`, `schema.sql` |
| Prompt injection | `"""` in a PDF could break out of the prompt | Triple quotes removed; prompts say material is data only | `services/ai_service.py`, `services/prompts.py` |

### Usability
- Mobile menu: already fixed by the Phase 11 slide-in sidebar (checked at 390 px)
- Home page placeholder text: already replaced in Phase 11
- Search kept after bookmarking (`request.full_path`) — `partials/material_card.html`
- Labels added to search box, subject filter and question box — `materials/list.html`, `materials/detail.html`
- Bug found: `index.html` used a `body_class` block that `base.html` didn't define — fixed in `base.html`

### Tests, CI and documents
- pytest: 5 tests (login, pending material 404 incl. delete, admin pages blocked, quiz scoring,
  malformed AI reply) using a separate `studymate_test` database — **5 passed**
- GitHub Actions: `.github/workflows/tests.yml` runs the tests on every push — **green**
- Versions pinned in `requirements.txt` (incl. `pypdf`, `google-genai`, `Flask-WTF`, `pytest`)
- Updated: `README.md`, `database.md` (all 8 tables), `architecture.md`, `testing.md`,
  `viva-notes.md`, `PROJECT_STATUS.md` (committed in `139f6c9`)
- Smaller commits, each referencing `#1`

### Database changes made on the existing database
```sql
ALTER TABLE quizzes DROP FOREIGN KEY fk_quizzes_material;
ALTER TABLE quizzes MODIFY material_id INT UNSIGNED NULL;
ALTER TABLE quizzes ADD CONSTRAINT fk_quizzes_material
    FOREIGN KEY (material_id) REFERENCES materials (id) ON DELETE SET NULL;
CREATE TABLE ai_usage (...);   -- see schema.sql
ALTER TABLE users ADD COLUMN failed_logins INT UNSIGNED NOT NULL DEFAULT 0,
                  ADD COLUMN locked_until DATETIME NULL;
```
*(All of these, plus `personal_summaries`, are now in `database/upgrade.sql` — see N4.)*

**Testing status:** Each fix tested manually and/or by script; 5 automated tests passed locally and
on GitHub Actions at the time.

---

## Mentor reviews 2 and 3 — comments on issue #1 ✅ Completed

**Date:** 2026-12-23 · Review 2 confirmed all review 1 fixes; reviews 2 and 3 found the items below.

| Item | Problem | Fix | Files |
|------|---------|-----|-------|
| Docs | Docs looked unchanged | They had never been committed — committed in `139f6c9` | docs, `PROJECT_STATUS.md` |
| N1 | Placeholder text from the old `.env.example` passed the secret-key check (it was over 32 characters) | Known placeholder texts added to the list of refused keys | `config.py` |
| N2 | Two AI requests at the same moment could both pass the daily limit (check, then count) | One atomic step: `INSERT IGNORE` the day's row, then `UPDATE ... WHERE request_count < 20`; allowed only if 1 row changed | `utils/ai_limits.py`, `routes/ai.py` |
| N3 | Parallel wrong-password requests could get more than 5 tries | One conditional `UPDATE` counts the attempt and sets the lock; refused if the account is already locked | `routes/auth.py`, `db.py` (`run_change` returns rows changed) |
| N4 | Existing databases had no way to get the new columns and tables | `database/upgrade.sql` + README section "Upgrading an existing database" | `database/upgrade.sql`, `README.md` |
| N5 | HTML written by the AI (e.g. "the `<title>` tag", `x<y`) disappeared or broke the answer | `&` and `<` escaped before Markdown, so it shows as text | `services/formatting.py` |
| N6 | `$` in code (PHP, shell) was treated as maths | Code blocks and inline code taken out before maths | `services/formatting.py` |
| N7 | Invalid escape sequence warning from `\(` in a docstring | Raw docstring | `services/formatting.py` |
| N8 | Students weren't told their PDF is sent to Google | Privacy note on the upload page and above the AI tools; "Privacy and AI" section in README | `materials/upload.html`, `materials/detail.html`, `README.md` |
| Comment | PDF size comment said "about 20 MB" | Updated to Google's documented 50 MB (we keep our own 15 MB limit) | `services/pdf_service.py` |

### Automated tests now
| File | Tests | Covers |
|------|-------|--------|
| `test_studymate.py` | 5 | Login, pending material 404, admin pages blocked, quiz scoring, malformed AI reply |
| `test_formatting.py` | 9 | Dangerous HTML, tables, maths, chemistry, N5 escaping, N6 code |
| `test_ai_material.py` | 4 | 30-page limit, PDF attached, text fallback, triple quotes removed |
| `test_personal_summaries.py` | 2 | Private summary, regenerate replaces own row |
| `test_login_lock.py` | 2 | Lock after 5 failures, success resets the counter |
| `test_ai_limit.py` | 2 | 20th allowed / 21st refused, admins unlimited |
| `test_calendar.py` | 3 | Valid/invalid `?month=` values, days marked, today, previous/next month (UI redesign) |

**Total: 27 passed** locally.

**Testing status:** All items fixed, tested and committed, each with `refs #1`.

---

## Before submission
- [ ] Check GitHub Actions is green on the latest push
- [x] Full manual regression pass (all phases + former "To confirm" rows in testing.md): done 2026-12-28, all passed
- [x] Reply on GitHub issue #1 summarising the review 2 and 3 fixes
- [ ] Optional (mentor suggestions): tests for S2 and B2; pin KaTeX to an exact version with
      SRI; a basic Content-Security-Policy header
- [x] Mermaid diagrams (Step 3): left as future work
- [ ] Optional: delete the unused `static/img/studymate-logo.svg`
