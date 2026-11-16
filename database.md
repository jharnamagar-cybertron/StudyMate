# StudyMate — Database Documentation

**Database:** MySQL, database name `studymate`
**Engine / charset:** InnoDB, utf8mb4
**Access:** PyMySQL with raw, parameterised SQL (no ORM)
**Schema file:** `database/schema.sql`

---

## Table: `users`
Stores every account (students and admins).

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| id | INT UNSIGNED | PRIMARY KEY, AUTO_INCREMENT | Unique user ID |
| full_name | VARCHAR(100) | NOT NULL | Display name |
| email | VARCHAR(255) | NOT NULL, UNIQUE | Login email (stored in lowercase) |
| password_hash | VARCHAR(255) | NOT NULL | Hashed password (never the real password) |
| role | ENUM('student','admin') | NOT NULL, DEFAULT 'student' | Controls access |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Deactivated users cannot log in |
| created_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Registration time |

**Used by:** registration, login, `create_admin.py`

**Notes**
- `UNIQUE (email)` stops two accounts using the same email, even if the app's own check is bypassed.
- Passwords are hashed with Werkzeug (scrypt with a random salt).
- New website registrations are always inserted with `role = 'student'`.

---

<!-- Other tables (subjects, materials, bookmarks, ...) to be added -->