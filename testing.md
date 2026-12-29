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
| 3 | Student (not uploader) views summary | No Regenerate button | Pass — *Phase 11: now shows "Generate my own summary" instead* |
| 4 | Admin regenerates | New summary replaces old | Pass |
| 5 | Scanned PDF | "no readable text" message | Pass — *Phase 11: scanned PDFs are now sent to Gemini as a PDF* |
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
| 5 | Scanned PDF | "no readable text" message | Pass — *see note on 8.2 #5* |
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
committed separately with a message referencing `#1`. Rows marked "Pass (2026-12-28)" were
"To confirm" until the final regression pass on 28 December 2026 (see below).

### S1 — Weak secret key refused
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `FLASK_SECRET_KEY=change-me` in .env, start app | Stops with RuntimeError | Pass |
| 2 | 64-character generated key | App starts, login works | Pass |

### B1 — README setup
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Schema/seed paths in README match `database/` | `schema.sql`, `seed.sql` | Pass |
| 2 | Follow README on a fresh, empty database | Registration works | Pass (2026-12-28) |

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
| 3 | Long PDF (50+ pages) | Summary ends with "first part of this document" note | Pass (2026-12-28) |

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
| 2 | Pending material page (student) | "AI tools … once an admin approves" card | Pass (2026-12-28) |
| 3 | AI action as student | `request_count` goes up by 1 | Pass (automated: `test_ai_limit.py`) |
| 4 | `request_count = 20`, then another AI request | Limit message, AI not called | Pass (automated: `test_ai_limit.py`) |
| 5 | AI action as admin | No limit for the admin | Pass (automated: `test_ai_limit.py`) |

### B6 / B7 / B8 / B9 — Smaller fixes
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `safe_next_url` with 8 values incl. `//evil.com`, `/\evil.com`, `/<tab>/evil.com` (`check_b6.py`) | Own paths allowed, all tricks blocked | Pass (8/8) |
| 2 | Bookmark / approve / delete return to the same page | Same page | Pass (2026-12-28) |
| 3 | Double-click Bookmark | No error (INSERT IGNORE) | Pass (2026-12-28) |
| 4 | Other student POSTs delete on a pending material | 404, material still exists | Pass (automated test) |
| 5 | Search `%` and `_` | No results; normal words still found | Pass (2026-12-28) |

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
| 2 | ☰ menu at 390 px | Bookmarks, My quizzes in slide-in menu; Logout in profile menu | Pass (2026-12-28) |
| 3 | Search, then bookmark a result | Returns to the same search results | Pass (2026-12-28) |
| 4 | Labels on search box, subject filter, question box | `<label for=…>` present (visually hidden) | Pass (checked in code) |

---

## Phase 11 — AI answer improvements (2026-12-22 to 2026-12-23)

### Step 1 — Formatted AI answers (Markdown, tables, KaTeX)
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Ask My Notes on a Numerical Methods PDF: Newton-Raphson worked example | Bold step titles, formulas drawn as maths, one iterations table, final **Answer:** | Pass |
| 2 | Summary with headings, lists and bold text | Formatted, not raw `**` or `#` | Pass |
| 3 | Dangerous HTML, maths and tables | Covered by `test_formatting.py` | Pass (automated) |

**Issues found and fixed**
- 3 tests failed with `TemplateNotFound: partials/maths.html` — the file hadn't been created. Created; tests passed.
- Tables showed with no borders — the CSS block for AI answers had never been added to `style.css`. Added.
- The first answers looked "cluttered and unclean" (user feedback): calculations ran into sentences.
  Prompts rewritten (calculations on their own lines, bold step titles, one table) and spacing improved in CSS.
- Quiz questions showed raw `$` signs — `quizzes/take.html` didn't load KaTeX. Fixed (also `result.html`).

### Step 1b — Chemistry (mhchem)
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | `$$\ce{6CO2 + 6H2O -> C6H12O6 + 6O2}$$` in an answer | Drawn as a chemical equation with an arrow | Pass |
| 2 | Chemistry kept intact by the formatter | Covered by `test_chemistry_is_kept_for_mhchem` | Pass (automated) |

### Step 2 — Sending the PDF itself to Gemini
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Biology PDF whose food-chain labels exist only inside an image; Ask My Notes about the food chain | Organisms named correctly (text extraction alone sees nothing) | Pass |
| 2 | Long PDF cut to 30 pages, short PDF sent whole, PDF attached to the request, text fallback still removes `"""` | Covered by `test_ai_material.py` | Pass (automated) |

### Personal summaries
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Another student creates their own summary | Private summary saved; shared summary unchanged | Pass (automated) |
| 2 | Regenerating replaces only your own row | Still one row for that student | Pass (automated) |
| 3 | In the browser: "Generate my own summary", then "Show the shared summary" | Own summary shown, shared one folded away | Pass (2026-12-28) |

---

## UI redesign — cozy green theme (2026-12-23)

Each step was installed, its file fingerprints (`shasum -a 256`) were compared with the expected
values, and the page was checked in the browser before committing.

| Step | Test | Expected result | Result |
|------|------|-----------------|--------|
| 1 | Home page logged out | Cream top bar, Fredoka headings, green pill buttons, green plaid, earthy feature cards | Pass |
| 1 | Student and admin pages | Dark green sidebar, cream cards, green chart colours | Pass |
| 1 | Phone width (390 px) | ☰ menu slides in dark green, white ✕ | Pass (2026-12-28) |
| 2 | Day / Sunset / Night buttons | Sky, hills, trees and page colours change; moon and stars at night | Pass |
| 2 | Choose Night, refresh | Still Night (saved in `localStorage`) | Pass (2026-12-28) |
| 2 | Click Ollie | Jumps, speech bubble shows the next tip, then bobs again | Pass |
| 2 | Logged in, open `/` | Buttons say "Go to dashboard" | Pass (2026-12-28) |
| 3 | Student dashboard | Forest banner "Welcome back, …!", calendar with today and quiz days marked | Pass |
| 3 | ‹ (previous month) | November 2026 with dots on the quiz days (19, 20 Nov) | Pass (2026-12-28) |
| 3 | `/dashboard?month=hello` | Current month, no error | Pass (automated: `test_calendar.py`) |
| 4 | Admin dashboard | No pink: earthy subject bars, forest banner, upload calendar, "All caught up!" | Pass |

**Issues found and fixed**
- The admin subject bars stayed pink after Step 1: their colours were a list of hex codes in
  `templates/admin/dashboard.html` (inline styles beat the stylesheet). Fixed in Step 4.
- A downloaded `ollie.svg` was changed on the way (9881 bytes instead of 2107). Recreated with a
  terminal heredoc; fingerprint then matched.
- Ollie stopped bobbing after a jump (the jump animation replaced it). Fixed by removing the jump
  class on `animationend`.

---

## Mentor reviews 2 and 3 — comments on issue #1 (2026-12-23)

| Item | Test | Expected result | Result |
|------|------|-----------------|--------|
| N1 | Old `.env.example` placeholder text as `FLASK_SECRET_KEY`, start app | Stops with RuntimeError | Pass |
| N2 | 20th AI request allowed, 21st refused; admin unlimited | `request_count` stops at 20; AI called only when allowed | Pass (automated: `test_ai_limit.py`) |
| N3 | 6 wrong passwords then the right one; 4 wrong then right | Locked and stays locked; counter reset after success | Pass (automated: `test_login_lock.py`) |
| N4 | Run `database/upgrade.sql` on an older database | New columns and tables added, data kept | Pass (2026-12-28) |
| N5 | `<title>` tag and `x<y` in an AI answer | Shown as text; the rest of the answer intact | Pass (automated: `test_formatting.py`) |
| N6 | PHP code with `$name`, inline `` `echo $HOME` `` | Kept as code, not turned into maths | Pass (automated: `test_formatting.py`) |
| N7 | `formatting.py` imports without a syntax error or escape warning | Tests load and run | Pass |
| N8 | Upload page and material page | Privacy notes visible | Pass (2026-12-28) |

**Issues found and fixed**
- `SyntaxError` in `services/formatting.py`: the docstring contained `"""` as an example, which ended it early. Reworded.
- `test_dangerous_html_is_removed` failed after N5 because dangerous HTML is now **escaped into text**
  instead of deleted. The test was updated to check that no real tags or attributes exist.

---

## Final manual regression pass (2026-12-28)

Before submission we ran a regression checklist of 37 checks across the whole system
(authentication, materials, bookmarks, admin, AI tools, quizzes, dashboards, UI and security),
then ran the remaining rows that were still marked "To confirm" in this file. **All passed.**

| Total recorded manual checks | Passed | Failed | Still to confirm |
|------------------------------|--------|--------|------------------|
| 155 | 155 | 0 | 0 |

---

## Automated tests (pytest)

**Files:** `tests/conftest.py`, 7 test files, `pytest.ini`
**Database:** separate `studymate_test`, rebuilt from `schema.sql` before every test
(a safety check refuses any database name not ending in `_test`).
**AI:** never called — `unittest.mock.patch` returns fake replies.
**Run locally:** `pytest -v` · **CI:** `.github/workflows/tests.yml` (GitHub Actions, MySQL 8.4 service)

| # | File | Test function | What it checks |
|---|------|---------------|----------------|
| 1 | test_studymate.py | `test_login` | Wrong password refused; correct password redirects to /dashboard |
| 2 | test_studymate.py | `test_pending_material_is_hidden_from_other_students` | 404 for viewing AND deleting someone else's pending material |
| 3 | test_studymate.py | `test_student_cannot_use_admin_pages` | Admin pages redirect a student; POST approve changes nothing |
| 4 | test_studymate.py | `test_quiz_is_scored_on_the_server` | Answers A, B, D for correct A, B, C → score 2 / 3 |
| 5 | test_studymate.py | `test_malformed_ai_reply_is_handled` | `{"questions": null}` → friendly message, no quiz saved |
| 6 | test_formatting.py | `test_dangerous_html_is_removed` | No real `<script>`, `<img>`, links or `href`; shown as text |
| 7 | test_formatting.py | `test_markdown_bold_and_table` | Bold and tables become HTML |
| 8 | test_formatting.py | `test_maths_is_kept_exactly` | `x_{n+1}` not turned into italics |
| 9 | test_formatting.py | `test_html_inside_maths_is_escaped` | `<` inside maths escaped |
| 10 | test_formatting.py | `test_chemistry_is_kept_for_mhchem` | `\ce{...}` kept for KaTeX |
| 11 | test_formatting.py | `test_tag_names_are_shown_as_text` | N5: `<title>` shown, next paragraph intact |
| 12 | test_formatting.py | `test_less_than_comparison_keeps_its_text` | N5: `x<y` doesn't swallow text |
| 13 | test_formatting.py | `test_dollar_signs_in_code_block_are_not_maths` | N6: PHP `$` variables stay code |
| 14 | test_formatting.py | `test_inline_code_is_kept_and_escaped` | N6: inline code kept and escaped |
| 15 | test_ai_material.py | `test_long_pdf_is_cut_to_the_page_limit` | Only the first 30 pages are sent |
| 16 | test_ai_material.py | `test_short_pdf_is_sent_whole` | Short PDF sent unchanged, not marked shortened |
| 17 | test_ai_material.py | `test_pdf_is_attached_to_the_ai_request` | The PDF is attached to the Gemini request |
| 18 | test_ai_material.py | `test_text_fallback_still_removes_triple_quotes` | Text mode keeps exactly the prompt's own `"""` |
| 19 | test_personal_summaries.py | `test_personal_summary_is_private_and_shared_summary_is_unchanged` | Private to its owner; shared summary untouched |
| 20 | test_personal_summaries.py | `test_regenerating_replaces_only_your_own_summary` | Still one row after regenerating |
| 21 | test_login_lock.py | `test_six_wrong_passwords_then_right_one_is_refused` | Lock after 5 failures, stays locked |
| 22 | test_login_lock.py | `test_fifth_wrong_password_locks_and_success_resets_counter` | Success resets the counter |
| 23 | test_ai_limit.py | `test_last_request_allowed_then_limit_reached` | 20th allowed, 21st refused, AI not called |
| 24 | test_ai_limit.py | `test_admin_has_no_limit` | Admins are never limited |
| 25 | test_calendar.py | `test_parse_month_accepts_a_valid_month` | "2026-11" becomes (2026, 11) |
| 26 | test_calendar.py | `test_parse_month_falls_back_to_this_month` | Missing or invalid `?month=` values show the current month |
| 27 | test_calendar.py | `test_build_month_marks_days_and_today` | Weeks start on Monday, marked days and today are correct, December → January |

**Results:**
- 2026-12-22: 5 passed locally; GitHub Actions green.
- 2026-12-23: **24 passed** locally (Python 3.14.10, pytest 9.2.0). GitHub Actions green.
- 2026-12-23 (after the UI redesign): **27 passed** locally.

---

## Before submission
- [x] Full manual regression pass (all phases above, including every former "To confirm" row): done 2026-12-28, all passed.
- [ ] Check GitHub Actions is green on the latest push.
