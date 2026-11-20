# StudyMate — Viva Notes

## Project in one sentence
StudyMate is a Flask and MySQL web application where students access study materials by
subject, and (later) use an external AI API to summarise notes and generate quizzes.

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
(navbar, messages, footer), and other pages extend it.

---

## Phase 3: Database

**Q: Why MySQL?**
A: Our data is structured and related (users, subjects, materials), which suits a relational database with keys and constraints.

**Q: Why raw SQL instead of an ORM?**
A: It keeps the database logic visible and easy to explain. We still prevent SQL injection with parameterised queries.

**Q: What does db.py do?**
A: It provides one function, `get_connection()`, so all database settings are in one place.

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

**Q: How do you stop a student from becoming an admin?**
A: Registration always inserts `role = 'student'` and ignores anything else sent with the form.
Admins are created only by running `create_admin.py` in the terminal.

**Q: How are admin pages protected?**
A: The `admin_required` decorator checks the session role before the page runs.
A student who types `/admin` is redirected with a permission message.

**Q: What is a decorator?**
A: A function that wraps another function. `@login_required` runs its check first and only then runs the page.

**Q: Why the same error for a wrong email and a wrong password?**
A: So an attacker cannot discover which emails are registered.

**Q: How do you prevent SQL injection?**
A: Every query uses `%s` placeholders, and PyMySQL escapes the values safely.

**Q: What is a Blueprint?**
A: A way to group related routes in a separate file. Auth routes live in `routes/auth.py`.

**Q: What happens at logout?**
A: `session.clear()` removes the login data, so protected pages redirect to login again.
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

**Q: Why are bookmark buttons POST forms and not links?**
A: GET requests should never change data. POST is an explicit action.

**Q: How do you stop students from seeing unapproved materials?**
A: Every query filters with `status = 'approved'`, and adding a bookmark checks it too.

**Q: How is the average quiz score calculated?**
A: quiz_attempts is joined to quizzes (which has user_id), then AVG(score * 100 / total_questions).

**Q: What is an open redirect, and how do you prevent it?**
A: An attacker could make our site redirect users to a harmful website. We only
redirect to paths starting with a single "/", which means our own site.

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
A: The database row is deleted, ON DELETE CASCADE removes its bookmarks and
quizzes, and the PDF file is removed from disk.

**Q: Why 404 for pending materials but 403 for delete?**
A: 404 hides that a pending material exists. 403 is used when the user can see the
material but is not allowed to delete it.

**Q: How does search prevent SQL injection?**
A: The search text is passed as a %s parameter, so it is always treated as text.

**Q: Why is the search form GET and not POST?**
A: Searching does not change data, and GET puts the search in the URL so it can be
bookmarked or shared.

**Q: What happens if the database insert fails after the file is saved?**
A: We delete the saved file, so the uploads folder and the database stay in sync.
---

## Phase 7: Admin

**Q: How do you stop students from using admin pages?**
A: Every admin route has @admin_required, which checks session["role"] == "admin".
Even a POST request sent directly is blocked.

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
A: No. StudyMate sends text to Google's Gemini model through its API and shows the reply.
We built the PDF processing, prompts, validation, error handling and storage.

**Q: What is the difference between the AI model, the API and your backend?**
A: The model (Gemini) is Google's trained AI. The API is how our program sends requests
to it over the internet. Our Flask backend reads the PDF, builds the prompt, calls the
API, checks the reply and saves or shows the result.

**Q: How does the AI flow work?**
A: Student → Flask route → PDF service (extract text) → AI service (prompt + Gemini API)
→ result checked → saved/shown → browser.

**Q: Why is all AI code in services/ai_service.py?**
A: Routes stay simple, all AI logic and error handling is in one place, and the AI
provider could be changed by editing one file.

**Q: What is a prompt? What is prompt engineering?**
A: A prompt is the written instruction sent with the text. We improved behaviour (e.g.
removing "According to your study material") by changing the prompt, not the code.
All prompts are in services/prompts.py.

**Q: How do you read text from PDFs?**
A: With the pypdf library. Scanned PDFs (images) have no text, so the user is told;
OCR was out of scope.

**Q: How do you handle large documents?**
A: Only the first 40,000 characters are sent, to stay within free-tier limits. Summaries
say when they cover only the first part.

**Q: What happens if the AI service is busy or fails?**
A: 503 (busy): retry once after 3 seconds, then use a backup model. 429 (rate limit):
use the backup model. Other errors and the 60-second timeout give a friendly message.
Nothing is saved when something fails.

**Q: Why save the summary?**
A: One AI call per material instead of one per visit — faster and saves free-tier quota.

**Q: How does quiz generation work?**
A: We ask Gemini for 10 questions in JSON format. Python checks each question (text,
4 different options, answer A-D, lengths). At least 8 must be valid. The quiz and its
questions are saved in one transaction.

**Q: Why not trust the AI's output directly?**
A: AI output can be wrong or badly formatted, so we validate it like user input.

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
A: Password hashing, parameterised SQL, server-side validation, role checks
(login_required/admin_required), session cookie settings (HttpOnly, SameSite), CSRF tokens,
secure uploads (signature check, random names, size limit, private folder), output escaping
(XSS), open-redirect protection, security headers, secrets in .env.

**Q: What would you add for a real deployment?**
A: Rate limiting on login, HTTPS with secure cookies, a production server instead of the
Flask development server, and debug mode turned off.