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