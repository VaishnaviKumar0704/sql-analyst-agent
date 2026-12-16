"""Safe execution of validated read-only SQL queries."""

import sqlite3
import time
from pathlib import Path
from urllib.parse import quote

from core.guard import validate_sql


def _result(sql, *, ok=False, columns=None, rows=None, truncated=False,
            elapsed_ms=0, error=None):
    return {
        "ok": ok,
        "sql": sql,
        "columns": columns or [],
        "rows": rows or [],
        "row_count": len(rows or []),
        "truncated": truncated,
        "elapsed_ms": elapsed_ms,
        "error": error,
    }


def run_query(sql, db_path="data/chinook.db", max_rows=500, timeout_s=5) -> dict:
    """Validate and run one query against a read-only SQLite database."""
    started = time.monotonic()
    cleaned = sql if isinstance(sql, str) else str(sql)
    try:
        allowed, validation = validate_sql(cleaned)
        if not allowed:
            return _result(cleaned, elapsed_ms=int((time.monotonic() - started) * 1000), error=validation)
        cleaned = validation
    except Exception as exc:
        return _result(cleaned, elapsed_ms=int((time.monotonic() - started) * 1000), error=f"Invalid query: {exc}")

    connection = None
    timed_out = False
    try:
        path = quote(Path(db_path).resolve().as_posix(), safe="/:")
        connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        connection.execute("PRAGMA query_only = ON")

        def timeout_handler():
            nonlocal timed_out
            if time.monotonic() - started >= timeout_s:
                timed_out = True
                return 1
            return 0

        connection.set_progress_handler(timeout_handler, 1000)
        cursor = connection.execute(cleaned)
        columns = [description[0] for description in cursor.description or ()]
        rows = cursor.fetchmany(max_rows + 1)
        truncated = len(rows) > max_rows
        rows = rows[:max_rows]
        elapsed = int((time.monotonic() - started) * 1000)
        return _result(cleaned, ok=True, columns=columns, rows=rows,
                       truncated=truncated, elapsed_ms=elapsed)
    except sqlite3.Error as exc:
        elapsed = int((time.monotonic() - started) * 1000)
        if timed_out or "interrupted" in str(exc).lower():
            seconds = int(timeout_s) if float(timeout_s).is_integer() else timeout_s
            unit = "second" if seconds == 1 else "seconds"
            message = f"Query took longer than {seconds} {unit} and was stopped"
        else:
            message = str(exc).splitlines()[0]
        return _result(cleaned, elapsed_ms=elapsed, error=message)
    except Exception as exc:
        return _result(cleaned, elapsed_ms=int((time.monotonic() - started) * 1000),
                       error=f"Unable to run query: {str(exc).splitlines()[0]}")
    finally:
        if connection is not None:
            connection.close()
