import os
import sqlite3

# Define the public API of this module
__all__ = [
    "get_db_connection",
    "get_all_modules",
    "get_module_by_code",
    "get_modules_by_code",
    "get_modules_by_tutor",
    "get_all_courses",
    "get_course_by_name",
    "get_courses_by_name",
    "get_modules_by_course",
    "get_courses_by_module",
    "get_courses_by_tutor"
]

# Establish connection to the SQLite database
def get_db_connection():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DB_PATH = os.path.join(BASE_DIR, 'university.db')
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# =========================================
# MODULE TOOLS
# =========================================

def get_all_modules():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            m.module_id,
            m.module_code,
            m.name,
            m.assessment,
            m.credits,
            t.tutor_name,
            m.start_date
        FROM modules m
        JOIN tutors t ON m.tutor_id = t.tutor_id
        ORDER BY m.module_code
    """)
    return [dict(row) for row in cursor.fetchall()]


def get_module_by_code(module_code):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            m.module_id,
            m.module_code,
            m.name,
            m.assessment,
            m.credits,
            t.tutor_name,
            m.start_date
        FROM modules m
        JOIN tutors t ON m.tutor_id = t.tutor_id
        WHERE m.module_code = ?
    """, (module_code,))

    module = cursor.fetchone()

    if module:
        return dict(module)

    return {"error": f"Module {module_code} was not found."}


def get_modules_by_code(module_codes):
    
    if not module_codes:
        return []

    conn = get_db_connection()
    cursor = conn.cursor()
    placeholders = ', '.join('?' for _ in module_codes)

    query = f"""
        SELECT
            m.module_id,
            m.module_code,
            m.name,
            m.assessment,
            m.credits,
            t.tutor_name,
            m.start_date
        FROM modules m
        JOIN tutors t ON m.tutor_id = t.tutor_id
        WHERE m.module_code IN ({placeholders})
        ORDER BY m.module_code
    """

    cursor.execute(query, module_codes)
    return [dict(row) for row in cursor.fetchall()]


def get_modules_by_tutor(tutor_name):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            m.module_id,
            m.module_code,
            m.name,
            m.assessment,
            m.credits,
            t.tutor_name,
            m.start_date
        FROM modules m
        JOIN tutors t ON m.tutor_id = t.tutor_id
        WHERE t.tutor_name LIKE ?
        ORDER BY m.module_code
    """, (f"%{tutor_name}%",))

    return [dict(row) for row in cursor.fetchall()]

# =========================================
# COURSE TOOLS
# =========================================

def get_all_courses():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            c.course_id,
            c.course_name,
            t.tutor_name AS course_leader
        FROM courses c
        JOIN tutors t ON c.course_leader_id = t.tutor_id
        ORDER BY c.course_name
    """)

    return [dict(row) for row in cursor.fetchall()]

def get_course_by_name(course_name):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            c.course_id,
            c.course_name,
            t.tutor_name AS course_leader
        FROM courses c
        JOIN tutors t ON c.course_leader_id = t.tutor_id
        WHERE c.course_name LIKE ?
    """, (f"%{course_name}%",))

    course = cursor.fetchone()

    if course:
        return dict(course)

    return {"error": f"Course {course_name} was not found."}

def get_courses_by_name(course_names):

    if isinstance(course_names, str):
        course_names = [course_names]

    results = []

    for course_name in course_names:
        results.append(get_course_by_name(course_name))

    return results


def get_modules_by_course(course_names):

    # Allow either a single course name or a list
    if isinstance(course_names, str):
        course_names = [course_names]

    if not course_names:
        return []

    conn = get_db_connection()
    cursor = conn.cursor()

    placeholders = ', '.join('?' for _ in course_names)

    query = f"""
        SELECT
            c.course_id,
            c.course_name,
            m.module_id,
            m.module_code,
            m.name,
            m.assessment,
            m.credits,
            t.tutor_name AS module_tutor,
            m.start_date
        FROM courses c
        JOIN course_modules cm ON c.course_id = cm.course_id
        JOIN modules m ON cm.module_id = m.module_id
        JOIN tutors t ON m.tutor_id = t.tutor_id
        WHERE c.course_name IN ({placeholders})
        ORDER BY c.course_name, m.module_code
    """

    cursor.execute(query, course_names)
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return results



def get_courses_by_module(module_code):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            m.module_code,
            m.name AS module_name,
            c.course_id,
            c.course_name,
            t.tutor_name AS course_leader
        FROM modules m
        JOIN course_modules cm ON m.module_id = cm.module_id
        JOIN courses c ON cm.course_id = c.course_id
        JOIN tutors t ON c.course_leader_id = t.tutor_id
        WHERE m.module_code = ?
        ORDER BY c.course_name
    """, (module_code,))

    return [dict(row) for row in cursor.fetchall()]


def get_courses_by_tutor(tutor_name):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            c.course_id,
            c.course_name,
            t.tutor_name AS course_leader
        FROM courses c
        JOIN tutors t ON c.course_leader_id = t.tutor_id
        WHERE t.tutor_name LIKE ?
        ORDER BY c.course_name
    """, (f"%{tutor_name}%",))

    return [dict(row) for row in cursor.fetchall()]