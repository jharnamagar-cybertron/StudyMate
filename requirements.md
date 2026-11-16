# StudyMate — Requirements

## 1. Project overview
StudyMate is an AI-powered student learning and study material management system,
built as a BCA 6th-semester project. Students can access study materials organised
by subject, bookmark them, and (in later phases) use AI to summarise materials,
generate quizzes and ask questions about their notes.

The AI features use an **external AI API**. StudyMate does **not** train its own AI model.

## 2. Users and roles
| Role | Description |
|------|-------------|
| Student | Registers on the website; browses subjects and materials, bookmarks, uses AI tools and quizzes |
| Admin | Created by the developer with `create_admin.py`; manages users, subjects and materials |

## 3. Functional requirements

### 3.1 Authentication *(implemented — Phase 4)*
- Student registration, login and logout
- Password hashing
- Session management
- Student and admin roles; admins cannot be created through the website

### 3.2 Student dashboard *(planned — Phase 5)*
- Welcome message, subjects, recent materials, bookmarks, basic progress

### 3.3 Study materials *(implemented — Phase 6)*
- Upload, view, download, delete (where authorised), search, filter by subject
- Uploaded materials need **admin approval** before other students can see them

### 3.4 Admin *(planned — Phase 7)*
- Admin dashboard; manage users, subjects and materials

### 3.5 AI features *(planned — Phase 8)*
- AI summarisation, question generation, quiz generation, Ask My Notes

### 3.6 Quiz and progress *(planned — Phase 9)*
- Take quizzes, submit answers, score calculation, attempt history, progress tracking
- Quizzes are **private** to the student who generated them

## 4. Non-functional requirements
- **Security:** hashed passwords, parameterised SQL queries, input validation,
  role-based access control, secrets kept in `.env` (never committed to GitHub)
- **Usability:** simple, responsive interface using Bootstrap
- **Maintainability:** beginner-readable code; routes grouped by module
- **Cost:** the AI API must be usable without payment

## 5. Technology stack
| Layer | Technology |
|-------|------------|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Backend | Python, Flask |
| Database | MySQL (accessed with PyMySQL and raw SQL, no ORM) |
| AI | External AI API (Gemini) — later phase |
| Version control | Git and GitHub (private repository) |

## 6. Out of scope (initial version)
- A full LMS, social features, video conferencing, a university ERP
- Training a custom AI model
- A general-purpose AI chatbot