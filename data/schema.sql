PRAGMA foreign_keys = ON;

-- =========================================
-- 1. TUTORS
-- =========================================

CREATE TABLE tutors (
    tutor_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tutor_name TEXT NOT NULL UNIQUE
);


-- =========================================
-- 2. COURSES
-- =========================================

CREATE TABLE courses (
    course_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_name TEXT NOT NULL UNIQUE,
    course_leader_id INTEGER NOT NULL,

    FOREIGN KEY (course_leader_id)
        REFERENCES tutors(tutor_id)
);


-- =========================================
-- 3. MODULES
-- =========================================

CREATE TABLE modules (
    module_id INTEGER PRIMARY KEY AUTOINCREMENT,
    module_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    assessment TEXT NOT NULL,
    credits INTEGER NOT NULL,
    tutor_id INTEGER NOT NULL,
    start_date TEXT NOT NULL,

    FOREIGN KEY (tutor_id)
        REFERENCES tutors(tutor_id)
);


-- =========================================
-- 4. COURSE_MODULES (MANY-TO-MANY)
-- =========================================

CREATE TABLE course_modules (
    course_id INTEGER NOT NULL,
    module_id INTEGER NOT NULL,

    PRIMARY KEY (course_id, module_id),

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id),

    FOREIGN KEY (module_id)
        REFERENCES modules(module_id)
);


-- =========================================
-- 5. INSERT TUTORS
-- =========================================

INSERT INTO tutors (tutor_name) VALUES
    ('Jon Zas-Jam'),
    ('Dr Naj Ul'),
    ('Dr A. I. Bot'),
    ('Jon French'),
    ('Caren F');


-- =========================================
-- 6. INSERT COURSES
-- =========================================

INSERT INTO courses (course_name, course_leader_id)
VALUES
    (
        'MSc Computing',
        1
    ),
    (
        'MSc Computing (with Artificial Intelligence)',
        3
    ),
    (
        'MSc Computing (with Cloud Computing)',
        5
    );


-- =========================================
-- 7. INSERT MODULES
-- =========================================

INSERT INTO modules
(module_code, name, assessment, credits, tutor_id, start_date)
VALUES
(
    'COMP101',
    'Introduction to Programming',
    '100% coursework',
    20,
    1,
    '2027-01-31'
),
(
    'COMP102',
    'Database Systems',
    '60% coursework, 40% examination',
    40,
    2,
    '2027-01-31'
),
(
    'COMP103',
    'Artificial Intelligence (AI)',
    '50% project, 50% examination',
    20,
    3,
    '2027-09-30'
),
(
    'COMP104',
    'Web Development',
    '50% project, 50% phase test',
    40,
    4,
    '2027-05-31'
),
(
    'COMP105',
    'Cloud Computing',
    '100% project',
    20,
    5,
    '2027-09-30'
),
(
    'COMP106',
    'Research Skills',
    '75% presentation, 25% test',
    20,
    1,
    '2027-09-30'
);


-- =========================================
-- 8. LINK MODULES TO COURSES
-- =========================================

INSERT INTO course_modules (course_id, module_id)
VALUES

-- MSc Computing
(1, 1),
(1, 2),
(1, 4),

-- MSc Computing (with Artificial Intelligence)
(2, 1),
(2, 3),
(2, 5),

-- MSc Computing (with Cloud Computing)
(3, 1),
(3, 4),
(3, 5);


-- =========================================
-- 9. EXAMPLE QUERY: COURSES, MODULES AND TUTORS
-- =========================================

-- SELECT
--     c.course_name,
--     leader.tutor_name AS course_leader,
--     m.module_code,
--     m.module_id,
--     m.name AS module_name,
--     tutor.tutor_name AS module_tutor,
--     m.credits,
--     m.start_date

-- FROM courses c

-- JOIN tutors leader
--     ON c.course_leader_id = leader.tutor_id

-- JOIN course_modules cm
--     ON c.course_id = cm.course_id

-- JOIN modules m
--     ON cm.module_id = m.module_id

-- JOIN tutors tutor
--     ON m.tutor_id = tutor.tutor_id

-- ORDER BY c.course_name, m.module_code;