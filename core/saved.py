"""SQLite storage for reusable questions, kept separate from the data DB."""

import sqlite3
import os
from datetime import datetime, timezone


def _ensure_parent(path):
    os.makedirs(os.path.dirname(os.fspath(path)) or ".", exist_ok=True)


def init_saved(path="data/saved.db"):
    """Create the saved questions table if needed."""
    _ensure_parent(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS saved_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT UNIQUE,
                created_at TEXT
            )"""
        )


def save_question(question, path="data/saved.db"):
    """Save a non-empty question once."""
    question = (question or "").strip()
    if not question:
        return
    init_saved(path)
    _ensure_parent(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "INSERT OR IGNORE INTO saved_questions (question, created_at) VALUES (?, ?)",
            (question, datetime.now(timezone.utc).isoformat()),
        )


def list_saved(path="data/saved.db"):
    """Return saved questions, newest first."""
    init_saved(path)
    _ensure_parent(path)
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT id, question, created_at FROM saved_questions ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def delete_saved(id, path="data/saved.db"):
    """Delete one saved question by ID."""
    init_saved(path)
    _ensure_parent(path)
    with sqlite3.connect(path) as connection:
        connection.execute("DELETE FROM saved_questions WHERE id = ?", (id,))
