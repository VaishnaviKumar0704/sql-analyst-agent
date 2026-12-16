"""Simple chart selection and Plotly figure construction."""

import re

import pandas as pd
import plotly.express as px


_DATE_NAME_PARTS = ("date", "month", "year", "day")
_DATE_VALUE = re.compile(r"^\d{4}(?:-\d{2})?$")
_PIE_TERMS = ("share", "percent", "proportion", "breakdown")


def _frame(columns, rows):
    """Build a dataframe while tolerating malformed row widths."""
    try:
        return pd.DataFrame(rows, columns=columns)
    except (ValueError, TypeError):
        return pd.DataFrame(columns=columns)


def choose_chart(columns, rows, question="") -> str | None:
    """Choose a chart type from result shape and content."""
    if not rows or len(rows) <= 1 or len(columns) <= 1:
        return None

    frame = _frame(columns, rows)
    if frame.empty:
        return None

    first = str(columns[0]).lower()
    date_axis = any(part in first for part in _DATE_NAME_PARTS)
    if not date_axis:
        date_axis = all(
            isinstance(value, str) and _DATE_VALUE.fullmatch(value.strip())
            for value in frame.iloc[:, 0].dropna()
        ) and frame.iloc[:, 0].notna().any()
    if date_axis:
        return "line"

    if len(columns) == 2 and len(rows) <= 6:
        question_lower = question.lower()
        if any(term in question_lower for term in _PIE_TERMS):
            return "pie"

    numeric_columns = [
        column for column in frame.columns[1:]
        if pd.to_numeric(frame[column], errors="coerce").notna().any()
    ]
    return "bar" if numeric_columns else None


def build_figure(columns, rows, question=""):
    """Build a clean Plotly chart for the result, or return None."""
    chart_type = choose_chart(columns, rows, question)
    if chart_type is None:
        return None

    frame = _frame(columns, rows)
    numeric_columns = [
        column for column in frame.columns[1:]
        if pd.to_numeric(frame[column], errors="coerce").notna().any()
    ]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    title = question.strip() or "Query results"
    if chart_type == "pie":
        value_column = numeric_columns[0] if numeric_columns else None
        if value_column is None:
            return None
        figure = px.pie(frame, names=columns[0], values=value_column, title=title)
    elif chart_type == "line":
        figure = px.line(frame, x=columns[0], y=numeric_columns, title=title, markers=True)
    else:
        figure = px.bar(frame, x=columns[0], y=numeric_columns, title=title, barmode="group")

    figure.update_layout(template="plotly_white", margin={"l": 50, "r": 25, "t": 70, "b": 50})
    if chart_type != "pie":
        figure.update_xaxes(title_text=str(columns[0]), automargin=True)
        y_title = str(numeric_columns[0]) if len(numeric_columns) == 1 else ", ".join(map(str, numeric_columns))
        figure.update_yaxes(title_text=y_title, automargin=True)
        if len(numeric_columns) == 1:
            figure.update_layout(showlegend=False)
    return figure
