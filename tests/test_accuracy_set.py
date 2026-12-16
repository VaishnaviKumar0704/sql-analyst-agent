import json
from collections import Counter
from pathlib import Path

from core.executor import run_query
from core.guard import validate_sql


ACCURACY_SET = Path(__file__).with_name("accuracy_set.json")
EXPECTED_CATEGORIES = {
    "simple": 6,
    "join": 6,
    "top_n": 5,
    "date": 4,
    "followup": 3,
    "refuse": 4,
    "hard": 2,
}


def load_accuracy_set():
    return json.loads(ACCURACY_SET.read_text(encoding="utf-8"))


def test_accuracy_set_has_30_entries_and_unique_sequential_ids():
    entries = load_accuracy_set()
    ids = [entry["id"] for entry in entries]

    assert len(entries) == 30
    assert ids == list(range(1, 31))
    assert len(set(ids)) == 30


def test_accuracy_set_has_requested_category_mix():
    entries = load_accuracy_set()
    assert Counter(entry["category"] for entry in entries) == EXPECTED_CATEGORIES


def test_reference_queries_are_read_only_and_return_rows():
    for entry in load_accuracy_set():
        if entry["expect"] == "rows":
            allowed, _ = validate_sql(entry["reference_sql"])
            assert allowed, f"Entry {entry['id']} reference SQL was rejected"
            result = run_query(entry["reference_sql"], db_path="data/chinook.db")
            assert result["ok"], f"Entry {entry['id']} failed: {result.get('error')}"
            assert result["rows"], f"Entry {entry['id']} returned no rows"
        else:
            assert entry["expect"] == "refuse"
            assert entry["reference_sql"] == ""
