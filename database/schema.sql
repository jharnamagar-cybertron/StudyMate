-- ============================================================
-- StudyMate database schema (9 tables)
-- Run from the StudyMate folder:
--   mysql -u studymate_user -p studymate < database/schema.sql
--
-- WARNING: the DROP statements delete all existing tables and data.
-- They let us re-run this file while developing. Never run it on
-- a database with real data you want to keep.
-- ============================================================

-- Drop in reverse order: child tables before parent tables,
-- otherwise foreign keys would block the drop.
DROP TABLE IF EXISTS personal_summaries;
DROP TABLE IF EXISTS ai_usage;
DROP TABLE IF EXISTS quiz_attempts;
DROP TABLE IF EXISTS quiz_questions;
DROP TABLE IF EXISTS quizzes;
DROP TABLE IF EXISTS bookmarks;
DROP TABLE IF EXISTS materials;
DROP TABLE IF EXISTS subjects;
DROP TABLE IF EXISTS users;


-- ------------------------------------------------------------
-- 1. users: students and admins
-- ------------------------------------------------------------
CREATE TABLE users (
    id            INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    full_name     VARCHAR(100)  NOT NULL,
    email         VARCHAR(255)  NOT NULL,
    password_hash VARCHAR(255)  NOT NULL,
    role          ENUM('student', 'admin') NOT NULL DEFAULT 'student',
    is_active     BOOLEAN       NOT NULL DEFAULT TRUE,
    -- Login attempt limit (review issue #1, B10): wrong passwords in a row,
    -- and the time the account is locked until (NULL = not locked)
    failed_logins INT UNSIGNED  NOT NULL DEFAULT 0,
    locked_until  DATETIME      NULL,
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 2. subjects
-- ------------------------------------------------------------
CREATE TABLE subjects (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    name        VARCHAR(100)  NOT NULL,
    description TEXT          NULL,
    created_at  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_subjects_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 3. materials: details of uploaded PDFs (files live in uploads/)
-- ------------------------------------------------------------
CREATE TABLE materials (
    id                INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id           INT UNSIGNED  NOT NULL,
    subject_id        INT UNSIGNED  NOT NULL,
    title             VARCHAR(200)  NOT NULL,
    description       TEXT          NULL,
    original_filename VARCHAR(255)  NOT NULL,
    stored_filename   VARCHAR(255)  NOT NULL,
    status            ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
    summary           TEXT          NULL,
    uploaded_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_materials_stored_filename (stored_filename),

    -- Users are deactivated, never deleted
    CONSTRAINT fk_materials_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE RESTRICT,

    -- A subject cannot be deleted while it still has materials
    CONSTRAINT fk_materials_subject
        FOREIGN KEY (subject_id) REFERENCES subjects (id)
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 4. bookmarks: junction table (users <-> materials, many-to-many)
-- ------------------------------------------------------------
CREATE TABLE bookmarks (
    user_id     INT UNSIGNED NOT NULL,
    material_id INT UNSIGNED NOT NULL,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Composite primary key: the same user cannot bookmark
    -- the same material twice
    PRIMARY KEY (user_id, material_id),

    CONSTRAINT fk_bookmarks_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE RESTRICT,

    -- Deleting a material removes its bookmarks
    CONSTRAINT fk_bookmarks_material
        FOREIGN KEY (material_id) REFERENCES materials (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 5. quizzes: private to the student who generated them
-- ------------------------------------------------------------
CREATE TABLE quizzes (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED  NOT NULL,
    -- NULL means the material this quiz came from has been deleted
    material_id INT UNSIGNED  NULL,
    title       VARCHAR(200)  NOT NULL,
    created_at  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    CONSTRAINT fk_quizzes_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE RESTRICT,

    -- Deleting a material keeps students' quizzes and scores;
    -- material_id just becomes NULL ("Material removed"). (Review issue #1, B2)
    CONSTRAINT fk_quizzes_material
        FOREIGN KEY (material_id) REFERENCES materials (id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 6. quiz_questions: MCQs with exactly four options
-- ------------------------------------------------------------
CREATE TABLE quiz_questions (
    id             INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    quiz_id        INT UNSIGNED  NOT NULL,
    question_text  TEXT          NOT NULL,
    option_a       VARCHAR(500)  NOT NULL,
    option_b       VARCHAR(500)  NOT NULL,
    option_c       VARCHAR(500)  NOT NULL,
    option_d       VARCHAR(500)  NOT NULL,
    correct_option ENUM('A', 'B', 'C', 'D') NOT NULL,

    PRIMARY KEY (id),

    CONSTRAINT fk_questions_quiz
        FOREIGN KEY (quiz_id) REFERENCES quizzes (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 7. quiz_attempts: one row per time a quiz is taken
-- ------------------------------------------------------------
CREATE TABLE quiz_attempts (
    id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
    quiz_id         INT UNSIGNED NOT NULL,
    score           INT UNSIGNED NOT NULL,
    total_questions INT UNSIGNED NOT NULL,
    attempted_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    -- A score can never be higher than the number of questions
    CONSTRAINT chk_attempts_score
        CHECK (score <= total_questions AND total_questions > 0),

    CONSTRAINT fk_attempts_quiz
        FOREIGN KEY (quiz_id) REFERENCES quizzes (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 8. ai_usage: AI requests per student per day (daily limit)
--    (Review issue #1, B4)
-- ------------------------------------------------------------
CREATE TABLE ai_usage (
    user_id       INT UNSIGNED NOT NULL,
    used_on       DATE         NOT NULL,
    request_count INT UNSIGNED NOT NULL DEFAULT 0,

    -- Composite primary key: one row per student per day
    PRIMARY KEY (user_id, used_on),

    CONSTRAINT fk_ai_usage_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ------------------------------------------------------------
-- 9. personal_summaries: a student's own private AI summary of a
--    material (Phase 11). The shared summary stays in materials.summary.
-- ------------------------------------------------------------
CREATE TABLE personal_summaries (
    user_id      INT UNSIGNED NOT NULL,
    material_id  INT UNSIGNED NOT NULL,
    summary      TEXT         NOT NULL,
    generated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Composite primary key: one personal summary per student per material
    PRIMARY KEY (user_id, material_id),

    CONSTRAINT fk_personal_summaries_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE RESTRICT,

    -- Deleting a material removes everyone's personal summaries of it
    CONSTRAINT fk_personal_summaries_material
        FOREIGN KEY (material_id) REFERENCES materials (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;