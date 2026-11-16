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