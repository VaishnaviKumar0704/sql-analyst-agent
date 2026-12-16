import csv
import io

from core.digest import run_digest
from core.export import result_to_csv
from core.saved import delete_saved, list_saved, save_question


def test_saved_questions_save_list_delete_and_ignore_empty(tmp_path):
    path = str(tmp_path / "saved.db")
    save_question("Count artists", path)
    save_question("Count artists", path)
    save_question("  ", path)

    entries = list_saved(path)
    assert len(entries) == 1
    assert entries[0]["question"] == "Count artists"
    delete_saved(entries[0]["id"], path)
    assert list_saved(path) == []


def test_result_to_csv_escapes_formulas_and_preserves_values():
    data = result_to_csv(
        ["formula", "number", "name"],
        [["=SUM(A1)", -5, "Köhler"]],
    )
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    assert rows[0] == ["formula", "number", "name"]
    assert rows[1] == ["'=SUM(A1)", "-5", "Köhler"]


def test_run_digest_keeps_going_after_failure(tmp_path):
    saved_path = str(tmp_path / "saved.db")
    save_question("Successful question", saved_path)
    save_question("Failing question", saved_path)

    def fake_ask(question, conversation):
        if question == "Failing question":
            raise RuntimeError("simulated failure")
        return {
            "ok": True,
            "explanation": "A canned explanation.",
            "columns": ["count"],
            "rows": [[3]],
            "sql": "SELECT 3",
            "row_count": 1,
        }

    path = run_digest(
        saved_path=saved_path,
        out_dir=str(tmp_path / "reports"),
        ask_fn=fake_ask,
        pause_s=0,
    )
    report = open(path, encoding="utf-8").read()
    assert "Successful question" in report
    assert "Failing question" in report
    assert "simulated failure" in report
    assert "1 succeeded, 1 failed" in report
