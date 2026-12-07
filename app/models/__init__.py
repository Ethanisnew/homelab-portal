"""Database models and connection management."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Tuple, Any

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import current_app

from app.config import config as cfg


@dataclass
class User:
    """User model."""
    id: int
    username: str
    password_hash: str
    created_at: datetime


@dataclass
class Todo:
    """Todo/task model."""
    id: int
    task: str
    completed: bool
    due_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime


@dataclass
class Note:
    """Note model."""
    id: int
    title: str
    content: str
    filename: str
    created_at: datetime
    updated_at: datetime


@dataclass
class FileRecord:
    """File upload model."""
    id: int
    filename: str
    filepath: str
    filesize: int
    uploaded_at: datetime


def get_db_connection():
    """Get a new database connection."""
    db_config = current_app.config.get("DB_CONFIG")
    if not db_config:
        db_config = {
            "host": cfg["default"].DB_HOST,
            "database": cfg["default"].DB_NAME,
            "user": cfg["default"].DB_USER,
            "password": cfg["default"].DB_PASS,
        }
    return psycopg2.connect(**db_config, cursor_factory=RealDictCursor)


@contextmanager
def db_cursor(commit: bool = True):
    """Context manager for database cursor with automatic commit/rollback."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initialize database tables."""
    with db_cursor() as cur:
        # Users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS portal_users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(80) UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Todos table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id SERIAL PRIMARY KEY,
                task TEXT NOT NULL,
                completed BOOLEAN DEFAULT FALSE,
                due_date TIMESTAMP WITH TIME ZONE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Notes table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id SERIAL PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                content TEXT NOT NULL,
                filename VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Files table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id SERIAL PRIMARY KEY,
                filename VARCHAR(255) NOT NULL,
                filepath TEXT NOT NULL,
                filesize BIGINT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create indexes
        cur.execute("CREATE INDEX IF NOT EXISTS idx_todos_completed_due ON todos (completed, due_date)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_notes_created ON notes (created_at DESC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_files_uploaded ON files (uploaded_at DESC)")


# --- Repository Functions ---

def get_user_by_username(username: str) -> Optional[dict]:
    """Get user by username."""
    with db_cursor(commit=False) as cur:
        cur.execute("SELECT * FROM portal_users WHERE username = %s", (username,))
        return cur.fetchone()


def get_all_todos() -> List[dict]:
    """Get all todos ordered by completion status and due date."""
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT id, task, completed, due_date, created_at, updated_at
            FROM todos
            ORDER BY completed ASC, due_date ASC NULLS LAST, id DESC
        """)
        return cur.fetchall()


def create_todo(task: str, due_date: Optional[str] = None) -> int:
    """Create a new todo and return its ID."""
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO todos (task, due_date) VALUES (%s, %s) RETURNING id",
            (task, due_date)
        )
        return cur.fetchone()["id"]


def toggle_todo(todo_id: int) -> Optional[bool]:
    """Toggle todo completion status. Returns new status or None if not found."""
    with db_cursor() as cur:
        cur.execute(
            "UPDATE todos SET completed = NOT completed, updated_at = CURRENT_TIMESTAMP WHERE id = %s RETURNING completed",
            (todo_id,)
        )
        result = cur.fetchone()
        return result["completed"] if result else None


def delete_todo(todo_id: int) -> bool:
    """Delete a todo. Returns True if deleted."""
    with db_cursor() as cur:
        cur.execute("DELETE FROM todos WHERE id = %s", (todo_id,))
        return cur.rowcount > 0


def get_all_notes() -> List[dict]:
    """Get all notes ordered by creation date (newest first)."""
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT id, title, filename, created_at, updated_at
            FROM notes
            ORDER BY created_at DESC
        """)
        return cur.fetchall()


def get_note_by_id(note_id: int) -> Optional[dict]:
    """Get note by ID including content."""
    with db_cursor(commit=False) as cur:
        cur.execute("SELECT * FROM notes WHERE id = %s", (note_id,))
        return cur.fetchone()


def create_note(title: str, content: str, filename: str) -> int:
    """Create a new note and return its ID."""
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO notes (title, content, filename) VALUES (%s, %s, %s) RETURNING id",
            (title, content, filename)
        )
        return cur.fetchone()["id"]


def delete_note(note_id: int) -> Optional[str]:
    """Delete a note and return its filename."""
    with db_cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s RETURNING filename", (note_id,))
        result = cur.fetchone()
        return result["filename"] if result else None


def get_all_files() -> List[dict]:
    """Get all uploaded files ordered by upload date (newest first)."""
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT id, filename, filesize, uploaded_at
            FROM files
            ORDER BY uploaded_at DESC
        """)
        return cur.fetchall()


def create_file_record(filename: str, filepath: str, filesize: int) -> int:
    """Create a file record and return its ID."""
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO files (filename, filepath, filesize) VALUES (%s, %s, %s) RETURNING id",
            (filename, filepath, filesize)
        )
        return cur.fetchone()["id"]