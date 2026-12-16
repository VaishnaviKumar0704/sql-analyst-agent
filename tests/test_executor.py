import sqlite3

from core.executor import run_query


def test_select_returns_columns_and_count():
    result = run_query("SELECT Name FROM Artist ORDER BY ArtistId LIMIT 3")
    assert result["ok"] is True
    assert result["columns"] == ["Name"]
    assert result["row_count"] == 3
    assert len(result["rows"]) == 3


def test_row_limit_marks_truncated():
    result = run_query("SELECT * FROM Track", max_rows=10)
    assert result["ok"] is True
    assert result["row_count"] == 10
    assert result["truncated"] is True


def test_drop_is_blocked_and_table_remains():
    result = run_query("DROP TABLE Artist")
    assert result["ok"] is False
    with sqlite3.connect("file:data/chinook.db?mode=ro", uri=True) as connection:
        assert connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='Artist'"
        ).fetchone() == (1,)


def test_bad_column_returns_readable_error():
    result = run_query("SELECT DefinitelyNotAColumn FROM Track")
    assert result["ok"] is False
    assert result["error"]


def test_recursive_query_times_out():
    sql = "WITH RECURSIVE counter(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM counter WHERE n < 1000000000) SELECT max(n) FROM counter"
    result = run_query(sql, timeout_s=1)
    assert result["ok"] is False
    assert result["error"] == "Query took longer than 1 second and was stopped"
