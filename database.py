"""SQLite database setup and CRUD operations for the Student Management System."""

import os
import sqlite3
from pathlib import Path

from schemas import StudentCreate, StudentUpdate

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "students.db"


def get_db_path() -> Path:
    """Return the configured SQLite database file path."""
    return Path(os.getenv("STUDENT_DB_PATH", str(DEFAULT_DB_PATH)))


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with dictionary-style row access."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the students table if it does not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                course TEXT NOT NULL,
                age INTEGER NOT NULL,
                email TEXT NOT NULL UNIQUE
            )
            """
        )
        conn.commit()


def create_student(student: StudentCreate) -> dict:
    """Insert a new student record and return the created row."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO students (name, course, age, email)
            VALUES (?, ?, ?, ?)
            """,
            (student.name.strip(), student.course.strip(), student.age, str(student.email)),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, name, course, age, email FROM students WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def list_students(course: str | None = None) -> list[dict]:
    """Return all students, optionally filtered by course name (case-insensitive)."""
    with get_connection() as conn:
        if course:
            rows = conn.execute(
                """
                SELECT id, name, course, age, email
                FROM students
                WHERE LOWER(course) = LOWER(?)
                ORDER BY id ASC
                """,
                (course.strip(),),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, course, age, email FROM students ORDER BY id ASC"
            ).fetchall()
    return [dict(row) for row in rows]


def get_student(student_id: int) -> dict | None:
    """Fetch a single student by ID, or return None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, course, age, email FROM students WHERE id = ?",
            (student_id,),
        ).fetchone()
    return dict(row) if row else None


def update_student(student_id: int, updates: StudentUpdate) -> dict | None:
    """Update one or more fields of an existing student and return the updated row."""
    existing = get_student(student_id)
    if existing is None:
        return None

    payload = updates.model_dump(exclude_unset=True)
    if not payload:
        return existing

    fields = []
    values = []
    for key in ("name", "course", "age", "email"):
        if key in payload and payload[key] is not None:
            val = payload[key].strip() if isinstance(payload[key], str) else payload[key]
            fields.append(f"{key} = ?")
            values.append(str(val) if key == "email" else val)

    if not fields:
        return existing

    values.append(student_id)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE students SET {', '.join(fields)} WHERE id = ?",
            values,
        )
        conn.commit()
    return get_student(student_id)


def delete_student(student_id: int) -> bool:
    """Delete a student by ID. Returns True if a row was deleted."""
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        return cursor.rowcount > 0
