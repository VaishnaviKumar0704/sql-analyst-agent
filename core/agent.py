"""Coordinate SQL generation, safe execution, and result presentation."""

from core.audit import log_query
from core.charts import build_figure, choose_chart
from core.explain import explain_result
from core.executor import run_query
from core.guard import validate_sql
from core.llm import generate_sql
from core.schema import get_schema, schema_to_prompt


def _response(question, *, ok=False, sql="", columns=None, rows=None,
              row_count=0, truncated=False, elapsed_ms=0, chart_type=None,
              figure=None, explanation="", error=None):
    return {
        "ok": ok,
        "question": question,
        "sql": sql,
        "columns": columns or [],
        "rows": rows or [],
        "row_count": row_count,
        "truncated": truncated,
        "elapsed_ms": elapsed_ms,
        "chart_type": chart_type,
        "figure": figure,
        "explanation": explanation,
        "error": error,
    }


def ask(question, conversation, db_path="data/chinook.db", sql_override=None,
        audit_path="data/audit.db") -> dict:
    """Answer one question and record its outcome in the audit database."""
    sql = ""
    try:
        if sql_override is None:
            schema_text = schema_to_prompt(get_schema(db_path))
            sql = generate_sql(question, schema_text, conversation.format_for_prompt())
        else:
            sql = sql_override

        if sql.strip() == "CANNOT_ANSWER":
            message = "I can't answer that from the available database tables and columns."
            log_query(question, sql, "cannot_answer", reason=message, path=audit_path)
            return _response(question, sql=sql, explanation=message, error=message)

        allowed, validation = validate_sql(sql)
        if not allowed:
            log_query(question, sql, "blocked", reason=validation, path=audit_path)
            return _response(question, sql=sql, error=validation)

        result = run_query(validation, db_path=db_path)
        if not result.get("ok"):
            log_query(question, result.get("sql", sql), "error",
                      reason=result.get("error") or "Query failed",
                      row_count=result.get("row_count", 0),
                      truncated=result.get("truncated", False),
                      elapsed_ms=result.get("elapsed_ms", 0), path=audit_path)
            return _response(
                question, sql=result.get("sql", sql), columns=result.get("columns"),
                rows=result.get("rows"), row_count=result.get("row_count", 0),
                truncated=result.get("truncated", False),
                elapsed_ms=result.get("elapsed_ms", 0), error=result.get("error"),
            )

        columns = result.get("columns", [])
        rows = result.get("rows", [])
        chart_type = choose_chart(columns, rows, question)
        figure = build_figure(columns, rows, question)
        explanation = explain_result(question, result.get("sql", sql), columns, rows)
        conversation.add_turn(question, result.get("sql", sql), columns, rows)
        log_query(question, result.get("sql", sql), "allowed",
                  row_count=result.get("row_count", len(rows)),
                  truncated=result.get("truncated", False),
                  elapsed_ms=result.get("elapsed_ms", 0), path=audit_path)
        return _response(
            question, ok=True, sql=result.get("sql", sql), columns=columns,
            rows=rows, row_count=result.get("row_count", len(rows)),
            truncated=result.get("truncated", False),
            elapsed_ms=result.get("elapsed_ms", 0), chart_type=chart_type,
            figure=figure, explanation=explanation,
        )
    except Exception as exc:
        message = str(exc).splitlines()[0] or "Unable to answer the question."
        log_query(question, sql, "error", reason=message, path=audit_path)
        return _response(question, sql=sql, error=message)
