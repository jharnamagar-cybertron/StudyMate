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