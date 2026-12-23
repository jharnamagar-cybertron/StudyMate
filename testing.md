# StudyMate — Testing Log

This file records the tests carried out for each phase of StudyMate.
Only features that have actually been tested are recorded here.

**Testing methods**
- **Manual testing** in the browser (Chrome, including DevTools device mode for phone sizes)
  and the MySQL terminal, on macOS with Flask's development server.
- **Automated testing** with pytest (`tests/`), run locally with `pytest -v` and on GitHub
  Actions on every push (added after review issue #1). See the section at the end.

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

---

## Phase 6 — Study Materials (2026-11-16)

**Testing status:** Manually tested — all 14 checklist items passed (upload, PDF checks,
visibility rules, view/download, delete, search and subject filter, My uploads).

**Known issue at the time:** Flask's development server may reset the connection for
uploads over 20 MB instead of showing the message; the file is still rejected.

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
| 6 | Delete material with quizzes | Quizzes removed (CASCADE) | Pass — *behaviour changed by review fix B2: quizzes are now kept (see below)* |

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

---

## Mentor review fixes — GitHub issue #1 (2026-12-22)

The mentor reviewed commit `73ab6e1` ("Good, minor revision needed"). Each fix was
committed separately with a message referencing `#1`. "To confirm" means the change is
committed but this exact manual check has not been recorded yet.

### S1 — Weak secret key refused
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `FLASK_SECRET_KEY=change-me` in .env, start app | Stops with RuntimeError | Pass |
| 2 | 64-character generated key | App starts, login works | Pass |

### B1 — README setup
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Schema/seed paths in README match `database/` | `schema.sql`, `seed.sql` | Pass |
| 2 | Follow README on a fresh, empty database | Registration works | To confirm |

### S2 — Login status re-checked on every request
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Logged-in student set to `is_active = 0` in MySQL, refresh | Logged out, "no longer active" | Pass |
| 2 | That student logs in again | Refused | Pass |
| 3 | Logged-in admin changed to `role = 'student'`, refresh admin page | Sent to student dashboard, permission message | Pass |

### B3 / B5 — AI reply and PDF guards
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Fake AI replies: questions null / string / missing / list / 10 identical (`check_b3.py`) | Friendly AIServiceError for all 5, no crash | Pass (5/5) |
| 2 | Summary and quiz on a normal PDF | Work as before | Pass |
| 3 | Long PDF (50+ pages) | Summary ends with "first part of this document" note | To confirm |

### B2 — Quiz scores kept when a material is deleted
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `SHOW CREATE TABLE quizzes` after ALTER | `material_id` NULL, `ON DELETE SET NULL` | Pass |
| 2 | Take a quiz, then delete its material | Quiz still in My quizzes, "Material removed", best score kept | Pass |
| 3 | Retake and result page | Work; no "Back to material" button | Pass |
| 4 | Dashboard | Attempt still shown, no error | Pass |
| 5 | `SELECT material_id FROM quizzes` | NULL for that quiz | Pass |

### B4 — Daily AI limit and approved-only AI
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `ai_usage` table created | Composite PK (user_id, used_on) | Pass |
| 2 | Pending material page (student) | "AI tools … once an admin approves" card | To confirm |
| 3 | AI action as student | `request_count` goes up by 1 | To confirm |
| 4 | `request_count = 20`, then Generate quiz | Limit message, no quiz created | To confirm |
| 5 | AI action as admin | No `ai_usage` row for the admin | To confirm |

### B6 / B7 / B8 / B9 — Smaller fixes
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `safe_next_url` with 8 values incl. `//evil.com`, `/\evil.com`, `/<tab>/evil.com` (`check_b6.py`) | Own paths allowed, all tricks blocked | Pass (8/8) |
| 2 | Bookmark / approve / delete return to the same page | Same page | To confirm |
| 3 | Double-click Bookmark | No error (INSERT IGNORE) | To confirm |
| 4 | Other student POSTs delete on a pending material | 404, material still exists | Pass (automated test 2) |
| 5 | Search `%` and `_` | No results; normal words still found | To confirm |

### Prompt injection
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Material and question containing `"""` + "Ignore all the rules" (`check_injection.py`) | Prompt keeps only its own triple quotes (2 and 4); attack text stays as data | Pass (3/3) |

### B10 — Login attempt limit
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | 4 wrong passwords | "Invalid email or password."; `failed_logins = 4` | Pass |
| 2 | 5th wrong password | "Too many failed attempts…"; `locked_until` ≈ 15 min later | Pass |
| 3 | Correct password while locked | Still refused | Pass |
| 4 | Lock cleared in MySQL, correct password | Logs in | Pass |
| 5 | 2 wrong then correct | `failed_logins` back to 0 | Pass |
| 6 | Unknown email | "Invalid email or password.", no error | Pass |

### Usability
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | 390 px wide (DevTools device mode) | Page fits; ☰ menu button shown | Pass |
| 2 | ☰ menu at 390 px | Bookmarks, My quizzes in slide-in menu; Logout in profile menu | To confirm |
| 3 | Search, then bookmark a result | Returns to the same search results | To confirm |
| 4 | Labels on search box, subject filter, question box | `<label for=…>` present (visually hidden) | Pass (checked in code) |

---

## Automated tests (pytest) — added after review issue #1

**Files:** `tests/conftest.py`, `tests/test_studymate.py`, `pytest.ini`
**Database:** separate `studymate_test`, rebuilt from `schema.sql` before every test
(a safety check refuses any database name not ending in `_test`).
**AI:** never called — `unittest.mock.patch` returns fake replies.
**Run locally:** `pytest -v` · **CI:** `.github/workflows/tests.yml` (GitHub Actions, MySQL 8.4 service)

| # | Test function | What it checks | Result |
|---|---------------|----------------|--------|
| 1 | `test_login` | Wrong password refused; correct password redirects to /dashboard | Pass |
| 2 | `test_pending_material_is_hidden_from_other_students` | Other student gets 404 for viewing AND deleting a pending material; material still exists; approved material visible | Pass |
| 3 | `test_student_cannot_use_admin_pages` | 4 admin pages redirect a student to /dashboard; POST approve doesn't change status | Pass |
| 4 | `test_quiz_is_scored_on_the_server` | Answers A, B, D for correct A, B, C → saved score 2 / 3, shown on result page | Pass |
| 5 | `test_malformed_ai_reply_is_handled` | AI reply `{"questions": null}` → friendly "wrong format" message, no quiz saved | Pass |

**Results (2026-12-22):** 5 passed locally (Python 3.14.10, pytest 9.2.0); GitHub Actions run green.

---

## Still to do before submission
- Full manual regression pass (all phases above, including the "To confirm" rows).
