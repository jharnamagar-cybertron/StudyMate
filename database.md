# StudyMate — Database Documentation

**Database:** MySQL, database name `studymate` (tests use a separate `studymate_test`)
**Engine / charset:** InnoDB, utf8mb4
**Access:** PyMySQL with raw, parameterised SQL (no ORM), through the helpers in `db.py`
**Schema file:** `database/schema.sql` (9 tables) · **Upgrade file:** `database/upgrade.sql` · **Sample data:** `database/seed.sql`

> **Warning:** `schema.sql` starts by dropping every table. Use it only to create a new,
> empty database. To bring an existing database up to date, run `database/upgrade.sql` instead
> (see section 4).

---

## 1. Overview

| # | Table | Purpose |
|---|-------|---------|
| 1 | `users` | Students and admins (login details, role, status, login lock) |
| 2 | `subjects` | Subjects that materials are grouped under |
| 3 | `materials` | Details of uploaded PDFs (the files themselves live in `uploads/`) |
| 4 | `bookmarks` | Which student bookmarked which material (many-to-many) |
| 5 | `quizzes` | AI-generated quizzes, private to the student who made them |
| 6 | `quiz_questions` | Multiple-choice questions belonging to a quiz |
| 7 | `quiz_attempts` | One row every time a quiz is taken (the score) |
| 8 | `ai_usage` | AI requests per student per day (daily limit) |
| 9 | `personal_summaries` | A student's own private AI summary of a material (Phase 11) |

### Relationships

    users ──< materials >── subjects
      │          │
      │          ├──< bookmarks >── users            (many-to-many through bookmarks)
      │          │
      │          ├──< personal_summaries >── users   (many-to-many: one summary per student per material)
      │          │
      └──< quizzes >── materials (optional: NULL if the material was deleted)
              │
              ├──< quiz_questions
              └──< quiz_attempts

    users ──< ai_usage                               (one row per user per day)

`──<` means "one to many", e.g. one user has many materials.

### What happens on delete (`ON DELETE` rules)

| Foreign key | Rule | Meaning |
|-------------|------|---------|
| materials.user_id → users | RESTRICT | Users who own data can't be deleted (they are deactivated instead) |
| materials.subject_id → subjects | RESTRICT | A subject can't be deleted while it has materials |
| bookmarks.user_id → users | RESTRICT | Same as above |
| bookmarks.material_id → materials | CASCADE | Deleting a material removes its bookmarks |
| personal_summaries.user_id → users | RESTRICT | Same as above |
| personal_summaries.material_id → materials | CASCADE | Deleting a material removes everyone's personal summaries of it |
| quizzes.user_id → users | RESTRICT | Same as above |
| quizzes.material_id → materials | **SET NULL** | Deleting a material **keeps** students' quizzes and scores; `material_id` becomes NULL and pages show "Material removed" |
| quiz_questions.quiz_id → quizzes | CASCADE | Questions belong to their quiz |
| quiz_attempts.quiz_id → quizzes | CASCADE | Attempts belong to their quiz |
| ai_usage.user_id → users | RESTRICT | Same as above |

---

## 2. Tables

### Table: `users`
Stores every account (students and admins).

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique user ID |
| full_name | VARCHAR(100) | NOT NULL | Display name |
| email | VARCHAR(255) | NOT NULL, UNIQUE | Login email (stored in lowercase) |
| password_hash | VARCHAR(255) | NOT NULL | Hashed password (never the real password) |
| role | ENUM('student','admin') | NOT NULL, DEFAULT 'student' | Controls access |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Inactive users cannot log in and are logged out on their next request |
| failed_logins | INT UNSIGNED | NOT NULL, DEFAULT 0 | Wrong passwords in a row (login limit) |
| locked_until | DATETIME | NULL | Account is locked until this time (NULL = not locked) |
| created_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Registration time |

**Used by:** registration, login, `create_admin.py`, `login_required` / `admin_required`, admin users page

**Notes**
- `UNIQUE (email)` stops two accounts using the same email, even if the app's own check is bypassed.
- Passwords are hashed with Werkzeug (scrypt with a random salt).
- New website registrations are always inserted with `role = 'student'`. Admins are created with `create_admin.py`.
- Every login attempt for a known email runs **one** UPDATE (Review 2, N3):

  ```sql
  UPDATE users SET
    locked_until  = IF(failed_logins + 1 >= 5, NOW() + INTERVAL 15 MINUTE, locked_until),
    failed_logins = IF(failed_logins + 1 >= 5, 0, failed_logins + 1)
  WHERE id = %s AND (locked_until IS NULL OR locked_until <= NOW());
  ```

  If the account is already locked, the `WHERE` matches nothing, 0 rows change, and the login is
  refused without checking the password. Because the check and the change happen in one statement,
  two requests at the same moment can't both slip through. A correct login sets both columns back
  to 0 / NULL. Times come from MySQL's `NOW()`.
- `is_active` and `role` are read from this table on **every** protected request, not only at login.

---

### Table: `subjects`
Subjects such as "Artificial Intelligence". Managed by admins.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique subject ID |
| name | VARCHAR(100) | NOT NULL, UNIQUE | Subject name |
| description | TEXT | NULL | Optional description |
| created_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When it was added |

**Used by:** subject pages, upload form, search filter, admin subject management

**Notes**
- A subject with materials cannot be deleted (checked in the route, and blocked by `ON DELETE RESTRICT` as a safety net).

---

### Table: `materials`
Details of each uploaded PDF. The PDF file is stored on disk in `uploads/` under a random name.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique material ID |
| user_id | INT UNSIGNED | NOT NULL, FK → users.id (RESTRICT) | Who uploaded it |
| subject_id | INT UNSIGNED | NOT NULL, FK → subjects.id (RESTRICT) | Which subject it belongs to |
| title | VARCHAR(200) | NOT NULL | Title shown to users |
| description | TEXT | NULL | Optional description |
| original_filename | VARCHAR(255) | NOT NULL | The file's original name (used for downloads) |
| stored_filename | VARCHAR(255) | NOT NULL, UNIQUE | Random UUID name on disk |
| status | ENUM('pending','approved','rejected') | NOT NULL, DEFAULT 'pending' | Approval status |
| summary | TEXT | NULL | The **shared** AI summary (NULL until generated) |
| uploaded_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Upload time |

**Used by:** browse/search, upload, details, view/download, delete, admin approval, AI features

**Notes**
- Student uploads start as `pending`; admin uploads are `approved` straight away.
- Only `approved` materials are shown to other students. Pending and rejected materials are visible only to the uploader and admins (others get 404).
- AI features only work on `approved` materials (admins may use them on any material).
- The shared summary can be created by anyone the first time, and replaced only by the uploader or an admin. Other students' own summaries go in `personal_summaries`.
- Search uses `LIKE` on title and description, with `%`, `_` and `\` escaped so they are searched for as normal characters.

---

### Table: `bookmarks`
Junction table for the many-to-many link between users and materials.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| user_id | INT UNSIGNED | PK (part 1), FK → users.id (RESTRICT) | The student |
| material_id | INT UNSIGNED | PK (part 2), FK → materials.id (CASCADE) | The bookmarked material |
| created_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When it was bookmarked |

**Notes**
- The composite primary key `(user_id, material_id)` means the same student can't bookmark the same material twice.
- New bookmarks use `INSERT IGNORE`, so two clicks at the same moment can't cause a duplicate-key error.
- Only approved materials can be bookmarked.

---

### Table: `quizzes`
A quiz generated by AI from one material. Private to the student who generated it.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique quiz ID (shown as a code like QZ-DUCV) |
| user_id | INT UNSIGNED | NOT NULL, FK → users.id (RESTRICT) | The student who owns the quiz |
| material_id | INT UNSIGNED | **NULL**, FK → materials.id (**SET NULL**) | Source material; NULL if it was deleted |
| title | VARCHAR(200) | NOT NULL | e.g. "Quiz: Intelligent Agents" |
| created_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When it was generated |

**Notes**
- Every quiz query checks `user_id`, so students can only see their own quizzes (others get 404).
- A quiz and all its questions are saved in **one transaction**: either everything is saved, or nothing is.
- Quiz queries use `LEFT JOIN materials`, so quizzes whose material was deleted still appear.

---

### Table: `quiz_questions`
Multiple-choice questions with exactly four options.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique question ID |
| quiz_id | INT UNSIGNED | NOT NULL, FK → quizzes.id (CASCADE) | The quiz it belongs to |
| question_text | TEXT | NOT NULL | The question (may contain LaTeX maths, drawn by KaTeX) |
| option_a … option_d | VARCHAR(500) | NOT NULL | The four options |
| correct_option | ENUM('A','B','C','D') | NOT NULL | The correct answer (never sent to the browser before submitting) |

**Notes**
- AI output is validated before saving: 4 different, non-empty options, a valid A–D answer, length limits, and no duplicate questions. At least 8 good questions are needed.

---

### Table: `quiz_attempts`
One row each time a student submits a quiz.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique attempt ID |
| quiz_id | INT UNSIGNED | NOT NULL, FK → quizzes.id (CASCADE) | Which quiz was taken |
| score | INT UNSIGNED | NOT NULL | Number of correct answers |
| total_questions | INT UNSIGNED | NOT NULL | Number of questions |
| attempted_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When it was taken |

**Notes**
- `CHECK (score <= total_questions AND total_questions > 0)` makes impossible scores impossible to save.
- The score is calculated on the server, never sent by the browser.
- There is no `user_id` here: the student is found through `quizzes.user_id`.
- Used for progress: `COUNT`, `AVG` and `MAX` of the percentage on the dashboard and My quizzes.

---

### Table: `ai_usage`
How many AI requests each student has made each day (daily limit of 20).

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| user_id | INT UNSIGNED | PK (part 1), FK → users.id (RESTRICT) | The student |
| used_on | DATE | PK (part 2) | The day |
| request_count | INT UNSIGNED | NOT NULL, DEFAULT 0 | AI requests made that day |

**Notes**
- The composite primary key `(user_id, used_on)` means one row per student per day.
- Each AI request checks and counts in **one** step (Review 2, N2):

  ```sql
  INSERT IGNORE INTO ai_usage (user_id, used_on, request_count) VALUES (%s, CURDATE(), 0);
  UPDATE ai_usage SET request_count = request_count + 1
  WHERE user_id = %s AND used_on = CURDATE() AND request_count < 20;
  ```

  The request is allowed only if the UPDATE changed exactly 1 row (`run_change` returns the number
  of rows changed). At 20, the `WHERE` matches nothing, so two requests at the same moment can't
  both pass — the old "check, then count" version had a gap between the two steps.
- The limit "resets" automatically because a new day means a new `used_on` value.
- Admins are not limited and get no rows here.
- A request is counted just before Gemini is called (so failed AI calls count too, as they still use quota). Requests that fail earlier (material not approved, unreadable PDF) are not counted.

---

### Table: `personal_summaries` (Phase 11)
A student's own private AI summary of a material, so they don't depend on the shared one.

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| user_id | INT UNSIGNED | PK (part 1), FK → users.id (RESTRICT) | The student |
| material_id | INT UNSIGNED | PK (part 2), FK → materials.id (CASCADE) | The material |
| summary | TEXT | NOT NULL | The AI summary |
| generated_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When it was (re)generated |

**Notes**
- The composite primary key `(user_id, material_id)` means one personal summary per student per material.
- Saving uses `INSERT ... ON DUPLICATE KEY UPDATE summary = %s, generated_at = CURRENT_TIMESTAMP`,
  so regenerating replaces the student's own row instead of adding a new one.
- Only the owner ever sees it (every query uses the session's `user_id`). The shared
  `materials.summary` is never changed by this.
- Counts towards the daily AI limit like any other AI request.

---

## 3. Useful queries (for checking and the viva)

```sql
-- All users with their status and login lock
SELECT id, email, role, is_active, failed_logins, locked_until FROM users;

-- Approved materials per subject
SELECT s.name, COUNT(m.id) AS approved
FROM subjects s LEFT JOIN materials m ON m.subject_id = s.id AND m.status = 'approved'
GROUP BY s.id, s.name;

-- A student's quiz progress (student id 2)
SELECT COUNT(qa.id) AS attempts, AVG(qa.score * 100.0 / qa.total_questions) AS average_percent
FROM quiz_attempts qa JOIN quizzes q ON q.id = qa.quiz_id
WHERE q.user_id = 2;

-- Today's AI usage
SELECT user_id, request_count FROM ai_usage WHERE used_on = CURDATE();

-- Personal summaries per material
SELECT material_id, COUNT(*) AS students FROM personal_summaries GROUP BY material_id;
```

---

## 4. Upgrading an existing database (`database/upgrade.sql`, Review 2 N4)

A database created before the mentor reviews is missing some changes. `upgrade.sql` applies them
without deleting any data:

- `quizzes.material_id` becomes NULL-able with `ON DELETE SET NULL`
- `users.failed_logins` and `users.locked_until` are added
- `ai_usage` and `personal_summaries` are created (`CREATE TABLE IF NOT EXISTS`)

Run it once: `mysql -u studymate_user -p studymate < database/upgrade.sql` (see README).
The developer's own database already had these changes applied by hand.
