"""Generate a simulated scheduled report for saved questions."""

import os
import time
from datetime import datetime

from core.agent import ask
from core.conversation import Conversation
from core.saved import list_saved


def _markdown_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def run_digest(saved_path="data/saved.db", out_dir="reports", ask_fn=ask,
               pause_s=4):
    """Run each saved question independently and write a Markdown digest."""
    questions = list_saved(saved_path)
    run_time = datetime.now()
    succeeded = failed = 0
    sections = []
    for saved in questions:
        question = saved["question"]
        try:
            result = ask_fn(question, Conversation())
            if not isinstance(result, dict):
                raise TypeError("Question runner returned an invalid result")
            if result.get("ok"):
                succeeded += 1
                columns = result.get("columns", [])
                rows = result.get("rows", [])
                table = "| " + " | ".join(_markdown_cell(c) for c in columns) + " |\n"
                table += "| " + " | ".join("---" for _ in columns) + " |\n"
                for row in rows[:10]:
                    table += "| " + " | ".join(_markdown_cell(v) for v in row) + " |\n"
                if not columns:
                    table = "_(No result columns.)_\n"
                section = (
                    f"## {question}\n\n"
                    f"{result.get('explanation') or 'Query completed.'}\n\n"
                    f"{table}\n"
                    f"```sql\n{result.get('sql', '')}\n```\n\n"
                    f"Row count: {result.get('row_count', len(rows))}"
                )
            else:
                failed += 1
                section = f"## {question}\n\nFailed: {result.get('error') or 'Query failed.'}"
        except Exception as exc:
            failed += 1
            section = f"## {question}\n\nFailed: {str(exc).splitlines()[0]}"
        sections.append(section)
        time.sleep(max(0, pause_s))

    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"digest_{run_time:%Y-%m-%d_%H%M}.md")
    content = (
        f"# Saved Questions Digest\n\n"
        f"Run time: {run_time:%Y-%m-%d %H:%M:%S}\n\n"
        f"{len(questions)} questions, {succeeded} succeeded, {failed} failed.\n\n"
        + "\n\n---\n\n".join(sections)
    )
    with open(path, "w", encoding="utf-8") as report:
        report.write(content)
    return path
