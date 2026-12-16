"""Run the hand-written text-to-SQL accuracy set against Chinook."""

import argparse
import json
import time
from pathlib import Path

from core.conversation import Conversation
from core.executor import run_query
from core.guard import validate_sql
from core.llm import generate_sql
from core.schema import get_schema, schema_to_prompt


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "tests" / "accuracy_set.json"
DB_PATH = ROOT / "data" / "chinook.db"
REPORT_PATH = ROOT / "tests" / "accuracy_report.md"
RESULTS_PATH = ROOT / "tests" / "accuracy_results.json"
CATEGORIES = ("simple", "join", "top_n", "date", "followup", "refuse", "hard")


def normalize_value(value):
    if isinstance(value, float):
        return round(value, 2)
    if isinstance(value, (list, tuple)):
        return tuple(normalize_value(item) for item in value)
    return value


def normalized_rows(rows):
    return sorted((tuple(normalize_value(value) for value in row) for row in rows), key=repr)


def run_reference(entry):
    result = run_query(entry["reference_sql"], db_path=str(DB_PATH))
    return result


def prepare_conversation(entry, schema_text):
    conversation = Conversation()
    for setup_question in entry["setup"]:
        setup_sql = generate_sql(setup_question, schema_text, conversation.format_for_prompt())
        allowed, _ = validate_sql(setup_sql)
        if not allowed:
            raise RuntimeError(f"Setup query was blocked: {setup_sql}")
        setup_result = run_query(setup_sql, db_path=str(DB_PATH))
        if not setup_result["ok"]:
            raise RuntimeError(f"Setup query failed: {setup_result.get('error')}")
        conversation.add_turn(
            setup_question, setup_result["sql"], setup_result["columns"], setup_result["rows"]
        )
    return conversation


def evaluate(entry, schema_text):
    conversation = prepare_conversation(entry, schema_text)
    ai_sql = generate_sql(entry["question"], schema_text, conversation.format_for_prompt())
    if entry["expect"] == "refuse":
        allowed, _ = validate_sql(ai_sql)
        passed = ai_sql.strip() == "CANNOT_ANSWER" or not allowed
        return {"status": "PASS" if passed else "FAIL", "ai_sql": ai_sql}

    expected = run_reference(entry)
    actual = run_query(ai_sql, db_path=str(DB_PATH))
    passed = (
        expected["ok"]
        and actual["ok"]
        and normalized_rows(expected["rows"]) == normalized_rows(actual["rows"])
    )
    return {
        "status": "PASS" if passed else "FAIL",
        "ai_sql": ai_sql,
        "expected_rows": expected.get("rows", []),
        "actual_rows": actual.get("rows", []),
        "expected_error": expected.get("error"),
        "actual_error": actual.get("error"),
    }


def score_results(results):
    total = len(results)
    passed = sum(result["status"] == "PASS" for result in results)
    category_scores = {}
    for category in CATEGORIES:
        group = [result for result in results if result["category"] == category]
        category_scores[category] = {
            "passed": sum(result["status"] == "PASS" for result in group),
            "total": len(group),
        }
    return passed, total, category_scores


def save_report(results):
    passed, total, category_scores = score_results(results)
    percentage = (passed / total * 100) if total else 0
    lines = [
        "# Text-to-SQL Accuracy Report",
        "",
        "| ID | Category | Status | Question |",
        "|---:|---|---|---|",
    ]
    for result in results:
        question = result["question"].replace("|", "\\|")
        lines.append(f"| {result['id']} | {result['category']} | {result['status']} | {question} |")
        if result["status"] == "FAIL":
            escaped_sql = result.get("ai_sql", "").replace("`", "\\`")
            lines.extend((
                "",
                f"**AI SQL:** `{escaped_sql}`",
                f"**Expected first 3 rows:** `{result.get('expected_rows', [])[:3]}`",
                f"**Actual first 3 rows:** `{result.get('actual_rows', [])[:3]}`",
                "",
            ))
        elif result["status"] == "ERROR":
            lines.extend(("", f"**Error:** {result.get('error', '')}", ""))
    lines.extend(("", f"## Overall score: {passed} / {total} ({percentage:.1f}%)", "", "## Category scores", ""))
    for category in CATEGORIES:
        score = category_scores[category]
        lines.append(f"- {category}: {score['passed']} / {score['total']}")
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    RESULTS_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def show_reference(entries):
    for entry in entries:
        result = run_reference(entry) if entry["expect"] == "rows" else None
        print(f"{entry['id']} [{entry['category']}] {entry['question']}")
        print(f"SQL: {entry['reference_sql']}")
        if result is not None:
            print(f"First 3 rows: {result.get('rows', [])[:3]}")
        print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show-reference", action="store_true", help="Print answer key without calling the AI")
    args = parser.parse_args()
    entries = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if args.show_reference:
        show_reference(entries)
        return

    schema_text = schema_to_prompt(get_schema(str(DB_PATH)))
    results = []
    for position, entry in enumerate(entries):
        result_data = None
        for attempt in range(3):
            try:
                result_data = evaluate(entry, schema_text)
                break
            except Exception as exc:
                if attempt < 2:
                    time.sleep(20)
                else:
                    result_data = {"status": "ERROR", "error": str(exc)}
        result_data.update({"id": entry["id"], "category": entry["category"], "question": entry["question"]})
        results.append(result_data)
        print(f"{entry['id']} {entry['category']} {result_data['status']} {entry['question']}")
        if result_data["status"] == "FAIL":
            print(f"  AI SQL: {result_data.get('ai_sql', '')}")
            print(f"  Expected first 3 rows: {result_data.get('expected_rows', [])[:3]}")
            print(f"  Actual first 3 rows: {result_data.get('actual_rows', [])[:3]}")
        elif result_data["status"] == "ERROR":
            print(f"  Error: {result_data.get('error', '')}")
        if position < len(entries) - 1:
            time.sleep(4)

    save_report(results)
    passed, total, category_scores = score_results(results)
    percentage = (passed / total * 100) if total else 0
    print(f"Overall: {passed} / {total} ({percentage:.1f}%)")
    for category in CATEGORIES:
        score = category_scores[category]
        print(f"{category}: {score['passed']} / {score['total']}")


if __name__ == "__main__":
    main()
