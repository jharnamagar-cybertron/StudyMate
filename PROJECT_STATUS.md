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

## In progress
- Phase 3 — Database