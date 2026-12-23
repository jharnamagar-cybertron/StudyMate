-- ============================================================
-- StudyMate database UPGRADE (Review 2, N4)
--
-- Use this ONLY if you created your database before December 2026
-- (before the review fixes and Phase 11). It adds the new tables and
-- columns WITHOUT deleting any data.
--
-- New databases don't need this: use schema.sql instead.
--
-- Run once, from the StudyMate folder:
--   mysql -u studymate_user -p studymate < database/upgrade.sql
-- If a step says "Duplicate column" or "already exists", that part
-- was already done and can be ignored.
-- ============================================================

-- 1. Review fix B2: deleting a material keeps students' quizzes and scores
ALTER TABLE quizzes DROP FOREIGN KEY fk_quizzes_material;
ALTER TABLE quizzes MODIFY material_id INT UNSIGNED NULL;
ALTER TABLE quizzes ADD CONSTRAINT fk_quizzes_material
    FOREIGN KEY (material_id) REFERENCES materials (id) ON DELETE SET NULL;

-- 2. Review fix B10: login attempt limit
ALTER TABLE users
    ADD COLUMN failed_logins INT UNSIGNED NOT NULL DEFAULT 0,
    ADD COLUMN locked_until  DATETIME     NULL;

-- 3. Review fix B4: daily AI limit
CREATE TABLE IF NOT EXISTS ai_usage (
    user_id       INT UNSIGNED NOT NULL,
    used_on       DATE         NOT NULL,
    request_count INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, used_on),
    CONSTRAINT fk_ai_usage_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Phase 11: personal summaries
CREATE TABLE IF NOT EXISTS personal_summaries (
    user_id      INT UNSIGNED NOT NULL,
    material_id  INT UNSIGNED NOT NULL,
    summary      TEXT         NOT NULL,
    generated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, material_id),
    CONSTRAINT fk_personal_summaries_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_personal_summaries_material
        FOREIGN KEY (material_id) REFERENCES materials (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;