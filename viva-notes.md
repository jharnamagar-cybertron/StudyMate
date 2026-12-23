# StudyMate — Viva Notes

## Project in one sentence
StudyMate is a Flask and MySQL web application where students access study materials by
subject, and use an external AI API (Google Gemini) to summarise notes, generate quizzes
and ask questions about their notes.

## Files to know really well (mentor's advice)
Be able to explain these from memory and make a small live change:
- `utils/auth_helpers.py` — `login_required`, `admin_required`, `get_current_user`
- `ask_gemini` in `services/ai_service.py` — retries, backup model, error handling
- The `ON DELETE` rules in `database/schema.sql` (summary table in `database.md`)
- `register_login_attempt` in `routes/auth.py` and `try_use_ai_request` in `utils/ai_limits.py` —
  why one UPDATE is safer than "check, then change"
- `format_ai_text` in `services/formatting.py` — the order of the steps and why

---

## Phase 1–2: Environment and foundation

**Q: Why Flask?**
A: It is lightweight and simple. We add only what we need, so every part of the code is easy to explain.

**Q: What is a virtual environment?**
A: A separate Python installation for this project, so its packages don't clash with other projects.

**Q: Why use a .env file?**
A: To keep secrets such as the database password and API key out of the source code and out of GitHub.

**Q: What is a template / base.html?**
A: Jinja2 templates are HTML with placeholders. `base.html` holds the shared layout
(top bar, sidebar, messages), and other pages extend it.

---

## Phase 3: Database

**Q: Why MySQL?**
A: Our data is structured and related (users, subjects, materials), which suits a relational database with keys and constraints.

**Q: Why raw SQL instead of an ORM?**
A: It keeps the database logic visible and easy to explain. We still prevent SQL injection with parameterised queries.

**Q: What does db.py do?**
A: It keeps all database access in one place with four functions:
`get_connection()` opens a connection with the settings from `.env`;
`fetch_all()` runs a SELECT and returns all rows; `fetch_one()` returns the first row (or None);
`run_change()` runs an INSERT, UPDATE or DELETE, commits it, and returns how many rows changed.
Rows come back as dictionaries (`row["title"]`) because of `DictCursor`.

**Q: Why does `run_change()` return the number of rows changed?**
A: The login lock and the AI limit use a conditional UPDATE. If it changed 1 row, the request is
allowed; if it changed 0 rows, the condition wasn't met (already locked, or limit reached).

**Q: How many tables are there?**
A: Nine: users, subjects, materials, bookmarks, quizzes, quiz_questions, quiz_attempts,
ai_usage (daily AI limit) and personal_summaries (each student's own summary).

**Q: What is `upgrade.sql` for?**
A: `schema.sql` drops every table, so it's only for a new database. `upgrade.sql` adds the columns
and tables that were added later, without deleting data, so an older copy of the database can be
brought up to date.

---

## Phase 4: Authentication

**Q: How are passwords stored?**
A: As hashes made with Werkzeug's `generate_password_hash` (scrypt plus a random salt).
A hash cannot be reversed. At login, `check_password_hash` hashes the typed password and compares.

**Q: What is a salt?**
A: Random text added before hashing, so two users with the same password get different hashes.

**Q: How does the app remember who is logged in?**
A: Flask's `session`. It stores `user_id`, `full_name` and `role` in a cookie signed with the secret key,
so users cannot change it.

**Q: Why does the app refuse to start with a weak secret key?**
A: Anyone who knows the key can sign their own session cookie, e.g. one that says `role = admin`.
The old example key `change-me` was public in the repo. Now `config.py` stops the app if the key
is missing, a known example or placeholder text, or shorter than 32 characters. The mentor found
that our first placeholder sentence was over 32 characters and would have been accepted, so known
placeholder texts are now refused too (N1).

**Q: How do you stop a student from becoming an admin?**
A: Registration always inserts `role = 'student'` and ignores anything else sent with the form.
Admins are created only by running `create_admin.py` in the terminal.

**Q: How are pages protected?**
A: With the `login_required` and `admin_required` decorators. Both call `get_current_user()`,
which looks the user up in the DATABASE on every request: if the account no longer exists or
`is_active` is false, the session is cleared and the user goes to login. `admin_required` checks
the role from the database, not from the cookie.

**Q: Why check the database on every request instead of trusting the session?**
A: The session is a snapshot from login time. If an admin deactivates a user or changes their role,
the old cookie would still work. The database is the source of truth. It costs one fast lookup by
primary key per page.

**Q: What is a decorator?**
A: A function that wraps another function. `@login_required` runs its check first and only then runs the page.

**Q: Why the same error for a wrong email and a wrong password?**
A: So an attacker cannot discover which emails are registered.

**Q: How do you stop someone guessing passwords?**
A: After 5 wrong passwords in a row the account is locked for 15 minutes. Every attempt runs ONE
UPDATE (`register_login_attempt`) that adds 1 to `failed_logins` and, on the 5th, sets
`locked_until`, but only `WHERE` the account isn't already locked. If 0 rows change, the account is
locked and the password isn't even checked. A correct login resets both columns. Times come from
MySQL's `NOW()`, so app and database can't disagree about the time.

**Q: Why one UPDATE instead of "read the count, then save count + 1"? (Review 2, N3)**
A: That's a race condition. An attacker can send many requests at the same moment: they all read
"4 failures", all pass the check, and all get to try a password. With one conditional UPDATE, MySQL
locks the row while it changes it, so the requests are handled one at a time and no extra tries slip
through. An automated test checks the lock.

**Q: Can someone lock another user out?**
A: Yes, for 15 minutes, by typing wrong passwords for their email. That's the known trade-off of a
simple per-account lock; larger systems add per-IP limits or CAPTCHAs.

**Q: How do you prevent SQL injection?**
A: Every query uses `%s` placeholders, and PyMySQL escapes the values safely.

**Q: What is a Blueprint?**
A: A way to group related routes in a separate file. Auth routes live in `routes/auth.py`.

**Q: What happens at logout?**
A: Logout is a POST form with a CSRF token. `session.clear()` removes the login data, so protected
pages redirect to login again.

---

## Phase 5: Student Dashboard

**Q: How do you count materials per subject, including subjects with none?**
A: A LEFT JOIN from subjects to materials with COUNT(m.id) and GROUP BY.
Subjects without materials still appear with 0.

**Q: What is the difference between JOIN and LEFT JOIN?**
A: JOIN keeps only matching rows. LEFT JOIN keeps every row from the left table,
filling missing values with NULL.

**Q: How do you know if a material is bookmarked by the current student?**
A: A LEFT JOIN on bookmarks for that student's ID. If no bookmark row exists, the
value is NULL, so `is_bookmarked` is 0.

**Q: Why is bookmarks a separate table?**
A: It is a many-to-many relationship. The composite primary key (user_id, material_id)
prevents duplicate bookmarks.

**Q: What happens if a student clicks Bookmark twice very fast?**
A: The insert uses `INSERT IGNORE`, so the second insert is skipped instead of causing a
duplicate-key error. Before, "check then insert" had a gap where both clicks could pass the check.

**Q: Why are bookmark buttons POST forms and not links?**
A: GET requests should never change data. POST is an explicit action.

**Q: How do you stop students from seeing unapproved materials?**
A: Every list query filters with `status = 'approved'`; a single material is loaded with
`get_viewable_material_or_404`; bookmarks and AI tools also require approval.

**Q: How is the average quiz score calculated?**
A: quiz_attempts is joined to quizzes (which has user_id), then AVG(score * 100 / total_questions).

**Q: What is an open redirect, and how do you prevent it?**
A: An attacker could make our site redirect users to a harmful website after they click a button.
All "go back" redirects use one helper, `safe_next_url()` in `utils/url_helpers.py`. It removes
tabs/newlines, treats `\` like `/` (as browsers do), and uses `urlparse` to reject anything with a
scheme (`https:`) or a host (`evil.com`). Only paths on our own site are allowed. The old check
missed `/\evil.com`.

**Q: Tell us about a bug you fixed.**
A: A redirect loop: a `return` line was indented outside its `if`, so the admin check
redirected everyone. In Python, indentation decides which lines belong to a block.

---

## Phase 6: Study Materials

**Q: How do you make sure an uploaded file is really a PDF?**
A: Two checks: the filename must end in .pdf, and the file content must start with
`%PDF-` (the PDF file signature). A renamed .exe or .txt fails the second check.

**Q: Why don't you save files with the user's filename?**
A: It can contain path tricks like `../../app.py` (path traversal) or overwrite
another file with the same name. We save under a random UUID name and keep the
original name only in the database.

**Q: Why are uploads not in the static folder?**
A: Files in static/ are public to anyone with the URL. Files in uploads/ are served
only through our routes, which check login and approval status first.

**Q: How do you limit file size?**
A: `MAX_CONTENT_LENGTH = 20 MB` in config. Flask rejects bigger requests with
error 413, and our error handler shows a friendly message.

**Q: What is multipart/form-data?**
A: The form encoding needed to send files. Without it, the file is not sent.

**Q: What happens when a material is deleted?**
A: The database row is deleted. ON DELETE CASCADE removes its bookmarks and personal summaries.
Students' quizzes and scores are KEPT: ON DELETE SET NULL sets `quizzes.material_id` to NULL, and
the quiz pages show "Material removed". Then the PDF file is removed from disk.

**Q: Why did you change quizzes from CASCADE to SET NULL?**
A: With CASCADE, deleting one material erased every student's quiz history for it. A student's
scores belong to the student, so they should survive. Queries use LEFT JOIN so these quizzes still
appear, and templates only build a link to the material if `material_id` is not NULL.

**Q: Why 404 for hidden materials but 403 for delete?**
A: 404 hides that a pending material exists. Delete loads the material the same way as viewing,
so someone else's pending material also gives 404. 403 is only used when the user can already
see the material (approved) but is not allowed to delete it.

**Q: How does search prevent SQL injection?**
A: The search text is passed as a %s parameter, so it is always treated as text.

**Q: Why do you escape `%` and `_` in the search?**
A: In SQL `LIKE`, `%` means "anything" and `_` means "any one character", so searching for `%`
matched every material. A backslash in front makes MySQL treat them as normal characters.
This is different from SQL injection, which the parameters already prevent.

**Q: Why is the search form GET and not POST?**
A: Searching does not change data, and GET puts the search in the URL so it can be
bookmarked or shared. After bookmarking a result, `request.full_path` sends the student back
to the same search.

**Q: What happens if the database insert fails after the file is saved?**
A: We delete the saved file, so the uploads folder and the database stay in sync.

---

## Phase 7: Admin

**Q: How do you stop students from using admin pages?**
A: Every admin route has `@admin_required`, which checks the user's role in the database.
Even a POST request sent directly is blocked. An automated test checks this.

**Q: How does material approval work?**
A: Student uploads are saved as 'pending'. The admin clicks Approve or Reject, which runs
UPDATE materials SET status = ... . Students only ever see 'approved' materials.

**Q: Why can't a subject with materials be deleted?**
A: The materials would have no subject. The app checks the count first, and the foreign
key ON DELETE RESTRICT blocks it in the database as a safety net.

**Q: How do you prevent duplicate subject names?**
A: The app checks before saving (friendly message), and the database has a UNIQUE constraint.

**Q: What does url_prefix do in a Blueprint?**
A: It adds a common start to every route in the file, e.g. "/admin" + "/users" = /admin/users.

**Q: How do the status tabs work?**
A: Each tab is a link with ?status=pending/approved/rejected/all. Flask reads it with
request.args, and only known values are accepted.

**Q: How are the dashboard counts calculated?**
A: One query with four COUNT(*) subqueries, so the database is called once.

**Q: Why is the user list read-only?**
A: To keep the scope simple. Admins can see users and their status; the project does not
need account editing.

---

## Phase 8: AI Integration

**Q: Did you train your own AI model?**
A: No. StudyMate sends the material to Google's Gemini model through its API and shows the reply.
We built the PDF processing, prompts, validation, formatting, error handling and storage.

**Q: What is the difference between the AI model, the API and your backend?**
A: The model (Gemini) is Google's trained AI. The API is how our program sends requests
to it over the internet. Our Flask backend prepares the PDF, builds the prompt, calls the
API, checks the reply and saves or shows the result.

**Q: How does the AI flow work?**
A: Student → Flask route (material must be approved) → PDF service (first 30 pages as a PDF, or
text if too big) → daily limit check-and-count → AI service (prompt + Gemini API) → result checked
→ saved/shown → formatter makes it safe HTML → browser draws maths with KaTeX.

**Q: Why is all AI code in services/ai_service.py?**
A: Routes stay simple, all AI logic and error handling is in one place, and the AI
provider could be changed by editing one file.

**Q: Explain `ask_gemini`.**
A: It checks the API key and model are set, creates a client with a 90-second timeout, attaches
the PDF if there is one, and tries the main model then the backup model. A 503 (server busy) is
retried once after 3 seconds; a 429 (rate limit) moves straight to the backup model; any other
error or a timeout raises `AIServiceError` with a friendly message. An empty reply is also an error.

**Q: What is a prompt? What is prompt engineering?**
A: A prompt is the written instruction sent with the material. We improved behaviour (e.g.
removing "According to your study material", or laying out worked maths solutions step by step)
by changing the prompt, not the code. All prompts are in services/prompts.py.

**Q: What is prompt injection and how do you handle it?**
A: Text in the material that tries to override our instructions, e.g. "ignore the rules above".
Every prompt tells the AI the material is data, not instructions. When we send text, it sits
inside triple quotes, so we remove any triple quotes from the material and the question (they
can't close the block early). It can't be made 100% safe, which is why AI output is also cleaned
before it's shown and quiz answers are always marked on the server.

**Q: How do you handle large documents?**
A: Only the first 30 pages are copied into a new PDF and sent. If that is still over 15 MB (big
scanned images), we send the text instead: the reader stops at 50,000 characters and only the first
40,000 go to the AI, so the summary can say it covers only the first part.

**Q: How do you stop one student using all the AI quota?**
A: The `ai_usage` table has one row per student per day, limit 20. Admins have no limit.
A new day means a new row, so it "resets" automatically. (How the check works is below, under N2.)

**Q: Why can't AI be used on pending materials?**
A: They haven't been checked by an admin yet. The route checks this on the server; the page also
hides the AI buttons, but that is only for user experience.

**Q: What happens if the AI service is busy or fails?**
A: 503 (busy): retry once after 3 seconds, then use a backup model. 429 (rate limit):
use the backup model. Other errors and the 90-second timeout give a friendly message.
Nothing is saved when something fails.

**Q: Why save the summary?**
A: One AI call per material instead of one per visit — faster and saves free-tier quota.

**Q: How does quiz generation work?**
A: We ask Gemini for 10 questions in JSON format. Python checks the reply really contains a list
of questions, checks each question (text, 4 different options, answer A-D, lengths), and removes
duplicates. At least 8 must be valid. The quiz and its questions are saved in one transaction.

**Q: Why not trust the AI's output directly?**
A: AI output can be wrong or badly formatted, so we validate it like user input. For example,
`{"questions": null}` used to crash the page with a 500 error; now it gives a friendly message.
An automated test checks this.

**Q: What is a transaction?**
A: SQL statements that succeed or fail together (commit / rollback). A quiz can never be
saved without its questions.

**Q: How are quizzes private?**
A: Every quiz query includes WHERE user_id = the logged-in user, so others get 404.

**Q: Is Ask My Notes a chatbot?**
A: No. It only answers questions about the topics of one selected material, which is sent
with every question. General knowledge is only used to explain terms from the material.
Unrelated questions are refused.

**Q: Why no vector database or embeddings?**
A: They are for searching many large documents. We answer about one material that fits in
a single request, so they would add complexity without benefit.

**Q: Why are the model names in .env?**
A: Google renames and retires models often. Changing .env needs no code changes.

---

## Phase 9: Quiz and Progress

**Q: How is the quiz score calculated, and why on the server?**
A: The browser only sends the chosen letters. The server compares them with
correct_option from the database. In the browser, students could change answers or the score.

**Q: Are correct answers sent to the browser?**
A: No. The quiz page only contains questions and options. Correct answers appear only on
the results page after submitting.

**Q: What is Post/Redirect/Get (PRG)?**
A: After a POST that changes data, the server redirects to a normal GET page. Refreshing
then only reloads the page and never resubmits the form, so no duplicate attempts.

**Q: How do radio buttons work in the quiz?**
A: The four options share one name (answer_<question id>), so only one can be selected.
"required" makes the browser ask for an answer; the server checks again.

**Q: Where are attempts stored?**
A: In quiz_attempts (quiz_id, score, total_questions, attempted_at). A CHECK constraint
makes sure the score is never higher than the number of questions.

**Q: How is progress calculated?**
A: quiz_attempts is joined with quizzes (which has user_id). COUNT gives attempts,
AVG(score * 100 / total) gives the average percentage, MAX gives the best score.

**Q: Why can't old attempts show a full review?**
A: Only the score is stored. The chosen answers are kept in the session just long enough to
show the review after submitting. Storing every answer would need an extra table.

**Q: Why did you move quiz pages out of ai.py?**
A: Taking a quiz is not AI. ai.py talks to the AI; quizzes.py runs quizzes. Each file has one job.

---

## Phase 10: Security

**Q: What is CSRF and how does StudyMate prevent it?**
A: Cross-Site Request Forgery: another website tricks a logged-in user's browser into
submitting a form to StudyMate. Every POST form includes a secret token (Flask-WTF); the
attacker's site cannot read it, so forged requests are rejected.

**Q: Why is logout a POST form instead of a link?**
A: Any website can trigger a GET request (e.g. with an image), so a GET logout could be
abused. POST with a CSRF token cannot.

**Q: What security headers did you add?**
A: X-Frame-Options: DENY (prevents clickjacking), X-Content-Type-Options: nosniff (browser
does not guess file types), Referrer-Policy: same-origin (page addresses not sent to other sites).

**Q: What happens when an unexpected error occurs?**
A: The 500 error handler shows a friendly page. Error details (tracebacks) are never shown
to users, because they could reveal information about the code.

**Q: Why does debug mode show a different error page?**
A: Debug mode is for developers and shows detailed errors. It must never be used in
production.

**Q: List the security measures in StudyMate.**
A: Password hashing, login attempt limit (atomic), strong secret key enforced, login status
re-checked in the database, parameterised SQL with escaped LIKE search, server-side validation,
role checks, session cookie settings (HttpOnly, SameSite), CSRF tokens, secure uploads (signature
check, random names, size limit, private folder), 404 for hidden materials, output escaping and
AI-answer cleaning (XSS), open-redirect protection, security headers, AI limits (atomic) and
prompt-injection protection, a privacy notice, secrets in .env.

**Q: What would you add for a real deployment?**
A: HTTPS with `SESSION_COOKIE_SECURE`, a production server instead of the Flask development
server, debug mode turned off, per-IP rate limiting on top of the account lock, a
Content-Security-Policy header, and KaTeX pinned to an exact version with an SRI hash.

---

## Phase 11: AI answer improvements

**Q: Why did you add formatting to AI answers?**
A: Plain text was fine for theory subjects but bad for maths, numerical methods and chemistry:
formulas, iteration tables and worked steps were hard to read. Now answers can have headings,
lists, tables, maths and chemical equations.

**Q: How does the AI answer become HTML? (`format_ai_text`)**
A: In this order: take out code, take out maths, escape `&` and `<`, convert Markdown to HTML,
clean it with nh3, put the maths back, put the code back. The result is marked safe with `Markup`
so Jinja2 doesn't escape it again. Templates use it as `{{ answer | ai_format }}`.

**Q: Why is AI output treated as untrusted?**
A: The AI's reply can be influenced by the PDF (prompt injection) or simply be wrong. If we
showed it as raw HTML, a material could make the AI write `<script>` and run code in another
student's browser (XSS). So AI text is cleaned exactly like user input.

**Q: What does nh3 do, and why `attributes={}`?**
A: nh3 is an HTML cleaner. It keeps only the tags on our allow-list (p, strong, ul, li, table,
code …) and removes everything else. With `attributes={}` it also removes every attribute, so
there can be no `onerror=`, `onclick=`, `href="javascript:…"` or `style`. Our answers don't need
any attributes, so the safest choice is none.

**Q: Why take the maths out BEFORE Markdown?**
A: Markdown would change the maths. In `x_n + y_n`, the underscores would become italics and the
formula would break. So each formula is swapped for a placeholder, Markdown runs, and the formula
is put back unchanged (but escaped) for KaTeX to draw.

**Q: Why take the code out before the maths? (Review 3, N6)**
A: Code often contains `$`, e.g. PHP `$name` or shell `echo $HOME`. The maths step would think
`$…$` was a formula. Taking code out first protects it.

**Q: Why escape `<` before Markdown? (Review 3, N5)**
A: If an answer said "use the `<title>` tag" or "if x<y", the cleaner treated it as a broken tag
and removed text, sometimes the rest of the answer. Escaping `<` to `&lt;` first means the student
sees exactly what the AI wrote, as harmless text. Dangerous HTML is now shown as text instead of
being deleted — both are safe, and an automated test checks no real tag gets through.

**Q: Why do the placeholders contain a random token?**
A: If they were fixed, like `MATH0`, a PDF could contain that word and confuse the formatter.
A new random token for every call can't be guessed.

**Q: What is KaTeX and what is its `trust` option?**
A: KaTeX is a JavaScript library that draws LaTeX maths in the browser. Some LaTeX commands can
add links or HTML (`\href`, `\htmlClass`); KaTeX's `trust` option decides whether those are allowed.
We leave it at the default, `false`, so they're refused. `throwOnError: false` shows bad maths as
text instead of breaking the page.

**Q: What is mhchem?**
A: A KaTeX add-on for chemistry. The AI writes `\ce{6CO2 + 6H2O -> C6H12O6 + 6O2}` and mhchem
draws proper subscripts and arrows.

**Q: Why send the PDF itself instead of its text?**
A: pypdf only extracts text. Equations, tables, diagrams and scanned pages are lost. Gemini can
read a PDF directly. We tested this with a Biology PDF whose food-chain labels exist only inside an
image: the text extraction found nothing, but Ask My Notes named the organisms correctly.

**Q: Why only the first 30 pages?**
A: Every page is processed like an image, which uses more of the free quota and takes longer.
30 pages covers normal class notes. Above 15 MB (e.g. big scans) we send the text instead.
Google allows up to 50 MB for an attached PDF; we stay lower on purpose.

**Q: Is this a privacy issue?**
A: Yes, the PDF is sent to Google. On the free tier Google may use requests to improve its
products. So the upload page and the material page tell students that AI features send the first
30 pages to Google Gemini (N8), and the README explains it. Only approved materials are sent.

**Q: Why did you add personal summaries?**
A: Only the uploader or an admin may replace the shared summary, so other students were stuck
with it. Now any student can create their own private version in `personal_summaries`. The shared
summary never changes, and `INSERT … ON DUPLICATE KEY UPDATE` keeps one row per student per material.

**Q: Why not Mermaid diagrams or AI images?**
A: Mermaid (for flows and cycles) was approved but put on hold to finish the review fixes first.
AI-drawn images and anatomy diagrams were rejected because they are slow and often wrong.

---

## Mentor reviews 2 and 3

**Q: What is a race condition? (N2, N3)**
A: A bug that only happens when two requests run at the same moment. Our old code did
"check, then change": read the AI count (19), decide it's below 20, then add 1. Two requests could
both read 19 and both be allowed. The fix is to check and change in ONE SQL statement:

    UPDATE ai_usage SET request_count = request_count + 1
    WHERE user_id = %s AND used_on = CURDATE() AND request_count < 20;

MySQL changes the row for one request at a time. If the limit is reached, the WHERE matches nothing,
0 rows change, and the request is refused. The login lock works the same way.

**Q: Why `INSERT IGNORE` before that UPDATE?**
A: The UPDATE can only change a row that exists. `INSERT IGNORE` creates today's row with count 0
if it isn't there yet, and does nothing if it already is.

**Q: How did you test the limit without calling Gemini 21 times?**
A: The test sets `request_count` to 19 in the test database, then sends 2 requests with the AI
replaced by a fake. The first is allowed (count 20), the second is refused, and the fake AI was
called only once.

**Q: What was N7?**
A: The docstring in `formatting.py` contained `\(`, which Python reads as an invalid escape
sequence and warns about. Making it a raw string (`r"""…"""`) fixes it.

**Q: What did you learn from the mentor's reviews?**
A: That working features aren't enough: setup must be reproducible (README, upgrade.sql), security
must cover changes after login (S2), edge cases (open redirects, LIKE wildcards, malformed AI
replies) and requests arriving at the same time (race conditions), AI output must be treated as
untrusted, users should be told where their data goes, and automated tests make sure fixes stay fixed.

---

## UI redesign (cozy green theme)

**Q: How did you change the whole app's look without editing every page?**
A: All colours are CSS variables in one place (`:root` in `style.css`). Bootstrap reads its colours
from variables too (`--bs-primary`), so overriding them recoloured every page at once.

**Q: Why did the admin bars stay pink after the theme change?**
A: Their colours were written in the template as inline styles (`style="background: #C2417F"`).
Inline styles beat the stylesheet, so we changed the colour list in the template itself.

**Q: How does the Day / Sunset / Night switch work?**
A: JavaScript changes one class on `<body>` (`sky-day`, `sky-sunset`, `sky-night`). The CSS for each
class sets colour variables for the sky, hills and trees, so everything changes together.

**Q: Where is the sky choice saved, and why not in the database?**
A: In the browser's `localStorage`. It is only a display preference, needs no login and costs no
server request. It is wrapped in try/catch because some browsers block storage (private mode).

**Q: Is the welcome page accessible?**
A: The sky buttons use `aria-pressed`, Ollie is a real `<button>` (works with Tab + Enter), the tip
bubble uses `aria-live` so screen readers read new tips, the scene is `aria-hidden`, and all
animations stop when "Reduce motion" is on.

**Q: How does the dashboard calendar work?**
A: One SQL query returns the day numbers in the chosen month when the student took a quiz
(`DISTINCT DAY(attempted_at)`); the admin version uses `uploaded_at`. Python's built-in `calendar`
module arranges the days into weeks, and the template marks those days and today.

**Q: How do the ‹ › buttons change month, and is that safe?**
A: They reload the page with `?month=2026-11`. That value comes from the user, so `parse_month()`
checks it; anything missing or invalid simply shows the current month. Three automated tests check this.

**Q: Why ask MySQL for today's date?**
A: Quiz and upload times are saved with MySQL's clock (`NOW()`), so using `CURDATE()` keeps "today"
consistent with the stored dates.

**Q: Why did you choose an owl as the mascot?**
A: Owls are a classic symbol of studying and wisdom; the "AI edition" holds a glowing tablet to show
the AI features, and as a night owl it stays awake in the Night sky.

---

## Testing and CI

**Q: How did you test StudyMate?**
A: Manual testing for every phase (recorded in testing.md), plus 27 automated pytest tests in 7
files: login and permissions, quiz scoring, malformed AI reply, safe formatting, the 30-page PDF
limit, personal summaries, the login lock, the AI limit and the calendar helper.

**Q: How do the tests avoid damaging real data?**
A: They use a separate `studymate_test` database, rebuilt from `schema.sql` before every test.
`conftest.py` refuses to run if the database name doesn't end in `_test`.

**Q: How do you test the AI without calling Gemini?**
A: `unittest.mock.patch` replaces the AI call with a fake function that returns the reply we
want to test, e.g. `{"questions": null}`. Tests are free, fast and don't need an API key.

**Q: What is the Flask test client?**
A: A fake browser in code: it sends requests to the app (log in, open pages, submit forms)
without a real server, and the test checks the response.

**Q: What is CI / GitHub Actions?**
A: Continuous Integration. On every push, GitHub starts a fresh machine with a MySQL server,
installs our pinned packages and runs `pytest`. A green tick means all tests passed; a red cross
shows a change broke something.

**Q: Why pin package versions in requirements.txt?**
A: So everyone (and GitHub Actions) installs exactly the versions we tested with. A new version
of a library could otherwise change behaviour without us noticing.

**Q: Give an example of a test catching something.**
A: After N5, `test_dangerous_html_is_removed` failed. It wasn't a bug: dangerous HTML was now
escaped into visible text instead of deleted, so the word `onerror=` appeared as text. We updated
the test to check for real tags and attributes instead. That's the value of tests: any change in
behaviour is noticed straight away.
