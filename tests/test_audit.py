import sqlite3

import pytest

from core.agent import ask
from core.audit import get_recent, get_stats, init_audit, log_query
from core.conversation import Conversation


@pytest.fixture
def audit_path(tmp_path):
    path = tmp_path / "audit.db"
    init_audit(path)
    return str(path)


def test_log_query_then_get_recent_returns_entry(audit_path):
    log_query("Count artists", "SELECT COUNT(*) FROM Artist", "allowed",
              row_count=1, path=audit_path)

    entries = get_recent(path=audit_path)
    assert len(entries) == 1
    assert entries[0]["question"] == "Count artists"
    assert entries[0]["status"] == "allowed"
    assert entries[0]["row_count"] == 1


def test_get_recent_returns_newest_first(audit_path):
    log_query("First", "SELECT 1", "allowed", path=audit_path)
    log_query("Second", "SELECT 2", "blocked", path=audit_path)

    assert [entry["question"] for entry in get_recent(path=audit_path)] == [
        "Second", "First"
    ]


def test_get_stats_counts_each_status(audit_path):
    for status in ("allowed", "blocked", "error", "cannot_answer",
                   "allowed", "error"):
        log_query("q", "SELECT 1", status, path=audit_path)

    assert get_stats(path=audit_path) == {
        "total": 6,
        "allowed": 2,
        "blocked": 1,
        "errors": 2,
        "cannot_answer": 1,
    }


def test_ask_blocks_drop_and_keeps_artist_table(audit_path):
    result = ask("anything", Conversation(), sql_override="DROP TABLE Artist",
                 audit_path=audit_path)

    assert result["ok"] is False
    assert get_recent(path=audit_path)[0]["status"] == "blocked"
    with sqlite3.connect("file:data/chinook.db?mode=ro", uri=True) as connection:
        assert connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='Artist'"
        ).fetchone() == (1,)


def test_ask_logs_successful_query(audit_path):
    result = ask("artist count", Conversation(),
                 sql_override="SELECT COUNT(*) FROM Artist",
                 audit_path=audit_path)

    assert result["ok"] is True
    assert get_recent(path=audit_path)[0]["status"] == "allowed"


def test_quote_in_question_is_stored_as_text(audit_path):
    question = "' OR 1=1 --"
    log_query(question, "SELECT 1", "allowed", path=audit_path)

    assert get_recent(path=audit_path)[0]["question"] == question
