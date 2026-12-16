"""SQLite-backed audit log for SQL questions and their outcomes."""

import sqlite3
import os
from datetime import datetime, timezone


def _ensure_parent(path):
    os.makedirs(os.path.dirname(os.fspath(path)) or ".", exist_ok=True)


def init_audit(path="data/audit.db"):
    """Create the audit table if it does not exist."""
    _ensure_parent(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                question TEXT,
                sql TEXT,
                status TEXT,
                reason TEXT,
                row_count INTEGER,
                truncated INTEGER,
                elapsed_ms INTEGER
            )"""
        )


def log_query(question, sql, status, reason="", row_count=0, truncated=False,
              elapsed_ms=0, path="data/audit.db"):
    """Append one audit event. Logging failures never disrupt the caller."""
    try:
        init_audit(path)
        timestamp = datetime.now(timezone.utc).isoformat()
        _ensure_parent(path)
        with sqlite3.connect(path) as connection:
            connection.execute(
                """INSERT INTO audit_log
                   (timestamp, question, sql, status, reason, row_count,
                    truncated, elapsed_ms)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (timestamp, question, sql, status, reason, row_count,
                 int(bool(truncated)), elapsed_ms),
            )
    except Exception:
        pass


def get_recent(limit=50, path="data/audit.db"):
    """Return the newest audit events first."""
    _ensure_parent(path)
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]


def get_stats(path="data/audit.db"):
    """Return counts for all supported statuses, including zero counts."""
    _ensure_parent(path)
    stats = {"total": 0, "allowed": 0, "blocked": 0, "errors": 0,
             "cannot_answer": 0}
    with sqlite3.connect(path) as connection:
        stats["total"] = connection.execute(
            "SELECT COUNT(*) FROM audit_log"
        ).fetchone()[0]
        for status, key in (("allowed", "allowed"), ("blocked", "blocked"),
                            ("error", "errors"),
                            ("cannot_answer", "cannot_answer")):
            stats[key] = connection.execute(
                "SELECT COUNT(*) FROM audit_log WHERE status = ?", (status,)
            ).fetchone()[0]
    return stats
