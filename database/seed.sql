-- ============================================================
-- StudyMate starting data
-- Run AFTER schema.sql:
--   mysql -u studymate_user -p studymate < database/seed.sql
-- The admin account is created separately by a Python script
-- (it needs a properly hashed password).
-- ============================================================

INSERT INTO subjects (name, description) VALUES
    ('Artificial Intelligence', 'Search algorithms, knowledge representation, machine learning basics'),
    ('Software Engineering',    'SDLC, requirements, design, testing and project management'),
    ('Java Programming',        'Object-oriented programming, collections, threads and JDBC'),
    ('Cyber Security',          'Security principles, cryptography, threats and defences'),
    ('Numerical Methods',       'Root finding, interpolation, numerical integration and differentiation');