# StudyMate — Project Status

## Completed

### Phase 1 — Environment (2026-11-05)
- Python 3.14.10, MySQL 9.7.4 LTS, Git 2.50.1, VS Code with Python extension
- GitHub account created (repository will be private)
- Gemini API key created (free tier)
- Testing: all tools verified from Terminal; MySQL root login works
- Known issues: none

### Phase 2 — Project foundation (2026-11-16)
- Files: app.py, config.py, .env (not committed), .env.example, .gitignore,
  templates/base.html, templates/index.html, static/css/style.css, README.md
- Flask app loads settings from .env via config.py
- Base template with Bootstrap 5 (CDN); home page renders
- App refuses to start if FLASK_SECRET_KEY is missing
- Runs on port 5001 (port 5000 conflicts with macOS AirPlay Receiver)
- Testing: home page 200, style.css 200, Bootstrap loads, missing-key test passes
- Known issues: no favicon (harmless 404)

### Phase 3 — Database (2026-11-16)
- Files: database/schema.sql, database/seed.sql, db.py; requirements.txt updated
- MySQL database `studymate` (utf8mb4) with dedicated user `studymate_user`
  (access limited to this database — least privilege)
- 7 tables: users, subjects, materials, bookmarks, quizzes, quiz_questions, quiz_attempts
- Constraints: primary/foreign keys, UNIQUE (email, subject name, stored filename),
  composite PK on bookmarks, CHECK on quiz scores, CASCADE/RESTRICT delete rules
- Seed data: 5 subjects
- Packages added: PyMySQL, cryptography (needed for MySQL 9 authentication)
- Testing: 7 tables created; 5 subjects inserted; duplicate subject rejected (1062);
  invalid foreign key rejected (1452); Flask read subjects through db.py
- Known issues: none

## In progress
- Phase 4 — Authentication