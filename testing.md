# StudyMate — Testing Log

This file records the tests carried out for each phase of StudyMate.
Only features that have actually been tested are recorded here.

**Testing method:** Manual testing in the browser (Chrome) and MySQL terminal,
on macOS with Flask's development server.

---

## Phase 4 — Authentication tests (2026-11-16)

| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Open /dashboard while logged out | Redirect to login | Pass |
| 2 | Register with mismatched passwords | "Passwords do not match." | Pass |
| 3 | Register with password < 8 chars | Length error | Pass |
| 4 | Register a valid student | Success message, redirect to login | Pass |
| 5 | Register an existing email | "already exists" error | Pass |
| 6 | Login with wrong password | "Invalid email or password." | Pass |
| 7 | Student login | Student dashboard, name in navbar | Pass |
| 8 | Student opens /admin | Blocked, permission message | Pass |
| 9 | Logout, then open /dashboard | Redirect to login | Pass |
| 10 | Admin login | Admin dashboard | Pass |
| 11 | Check users table in MySQL | Correct roles; passwords stored as hashes | Pass |
---

## Phase 5 — Student Dashboard tests (2026-11-16)

**Test data:** 3 temporary materials inserted by SQL (2 approved, 1 pending).

| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Open dashboard as a student | 5 subjects, counts, quizzes 0, average "–" | Pass |
| 2 | Recently uploaded materials | Approved materials only; pending hidden | Pass |
| 3 | Subjects page | Correct approved-material counts | Pass |
| 4 | Open one subject | Only that subject's approved materials | Pass |
| 5 | Open /subjects/999 | 404 Not Found | Pass |
| 6 | Bookmark a material | Success message; button changes; same page | Pass |
| 7 | Bookmarks page | Bookmarked material listed | Pass |
| 8 | Dashboard bookmarks section | Bookmarked material shown | Pass |
| 9 | Remove bookmark | Removed from all lists | Pass |
| 10 | Another student's bookmarks | Empty (bookmarks are private) | Pass |
| 11 | Admin opens /dashboard | Redirected to /admin, no loop | Pass |

**Bugs found and fixed during testing**
- Redirect loop between /dashboard and /admin: wrong indentation of a `return`
  in `admin_required` (`utils/auth_helpers.py`), so every user was redirected.
- BuildError "Could not build url for endpoint 'dashboard'": one `url_for` in
  `routes/auth.py` still used the old endpoint name; changed to `student.dashboard`.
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
---

## Phase 7 — Admin tests (2026-11-16)

| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Student opens /admin/users | Redirected with permission message | Pass |
| 2 | Student uploads 2 PDFs | Both pending | Pass |
| 3 | Admin dashboard | Counts correct; pending highlighted and listed | Pass |
| 4 | Approve from dashboard | Removed from pending; count updated | Pass |
| 5 | Reject from dashboard | Removed from pending | Pass |
| 6 | Manage materials tabs | Correct materials and counts per status | Pass |
| 7 | Approve from Rejected tab | Moves to Approved; stays on same tab | Pass |
| 8 | Delete from Manage materials | Confirm, delete, return to same tab | Pass |
| 9 | Users page | All users, roles, Active/Inactive, upload counts, read-only | Pass |
| 10 | Add subject: empty name / duplicate name | Error messages | Pass |
| 11 | Add a new subject | Listed; visible to students | Pass |
| 12 | Edit a subject (same name) | Saved | Pass |
| 13 | Subject with materials | Delete button disabled | Pass |
| 14 | Delete a subject with 0 materials | Deleted | Pass |
| 15 | Student My uploads after approval | Approved badges | Pass |
---

## Phase 8 — AI Integration tests (2026-11-16 to 2026-11-19)

### 8.1 Setup
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Run `check_ai.py` with a retired model name | 404 explained; model list shown | Pass |
| 2 | Run `check_ai.py` with a valid model | "SUCCESS: the AI setup works." | Pass |

### 8.2 AI summary
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Generate summary for a text PDF | Overview, bullet points, key terms; saved | Pass |
| 2 | Refresh page | Summary still shown (no new AI call) | Pass |
| 3 | Student (not uploader) views summary | No Regenerate button | Pass |
| 4 | Admin regenerates | New summary replaces old | Pass |
| 5 | Scanned PDF | "no readable text" message | Pass |
| 6 | Wrong model name in .env | Friendly "rejected" message | Pass |
| 7 | Wi-Fi off | Friendly "could not be reached" message | Pass |

**Issue found:** Gemini often returned `503 UNAVAILABLE` (high demand).
**Fix:** automatic retry + backup model; switched to less busy "lite" models.

### 8.3 AI quiz generation
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Generate quiz | 8-10 questions, 4 options each, correct answer marked | Pass |
| 2 | My quizzes page | Quiz listed with question count | Pass |
| 3 | Second quiz on same material | New quiz with different questions | Pass |
| 4 | Another student / admin opens quiz URL | 404 (private) | Pass |
| 5 | Scanned PDF | "no readable text" message | Pass |
| 6 | Delete material with quizzes | Quizzes removed (CASCADE) | Pass |

**Issue found:** `TemplateNotFound: quizzes/view.html` (folder created in wrong place). Fixed.

### 8.4 Ask My Notes
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Question covered by the material | Relevant answer | Pass |
| 2 | Term only mentioned in material ("what is a chatbot") | Complete general explanation | Pass |
| 3 | Unrelated question (World Cup, baking a cake) | "This question is not related to this material…" | Pass |
| 4 | Empty question | "Please type a question." | Pass |
| 5 | HTML typed into question | Shown as text (escaped) | Pass |

**Prompt improvements made during testing (user feedback)**
- Removed "According to your study material…" at the start of answers.
- Answers were incomplete for terms the notes only mention; the prompt now allows
  general knowledge for those terms while still refusing unrelated questions.
  ---

## Phase 9 — Quiz and Progress tests (2026-11-19)

| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | My quizzes | Attempts 0, best score –, Take quiz button | Pass |
| 2 | Take quiz | Radio buttons, no answers shown, empty history | Pass |
| 3 | Submit with an unanswered question | Browser asks for an answer | Pass |
| 4 | Submit all answers | Score and percentage; correct answers green, wrong red | Pass |
| 5 | Refresh results page | Same results; no resubmit; no duplicate attempt | Pass |
| 6 | Retake | Attempt history shows earlier attempt | Pass |
| 7 | My quizzes after two attempts | Attempts 2, best score correct | Pass |
| 8 | Dashboard | Attempts, average score, recent results correct | Pass |
| 9 | Generate a new quiz | Lands on take-quiz page | Pass |
| 10 | Another student opens a quiz URL | 404 | Pass |
| 11 | quiz_attempts table | One row per attempt with score and total | Pass |
---

## Phase 10 — Security changes tests (2026-11-20)

| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Normal use (bookmark, upload, quiz, admin approve) | Works as before | Pass |
| 2 | Logout button | Logged out | Pass |
| 3 | Open /logout in the address bar | Friendly 405, still logged in | Pass |
| 4 | Delete csrf_token in DevTools, submit login | "Your form expired…", not logged in | Pass |
| 5 | Open a page that does not exist | Friendly 404 | Pass |
| 6 | Open /quizzes/999 | Friendly 404 | Pass |
| 7 | Check response headers in DevTools | Security headers present | Pass |
| 8 | MySQL stopped, Flask without debug | Friendly 500, no traceback | Pass |

**Issue found:** `TemplateNotFound: error.html` (file not yet created). Fixed.