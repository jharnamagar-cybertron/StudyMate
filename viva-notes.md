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