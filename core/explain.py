"""Plain-English summaries of SQL query results."""

import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")


def explain_result(question, sql, columns, rows) -> str:
    """Ask Gemini for a short result explanation, with a safe fallback."""
    row_count = len(rows)
    fallback_question = (question or "The query").strip().rstrip("?.! ")
    fallback = f"{fallback_question} returned {row_count} row{'s' if row_count != 1 else ''}."

    try:
        if not GEMINI_API_KEY or not GEMINI_MODEL:
            return fallback
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""Explain this query result in 2 or 3 short sentences in plain English for a non-technical business reader.
Say what tables and filters were used, and what the result shows. Do not invent numbers that are not in the data. Do not use SQL jargon.

Question: {question}
SQL: {sql}
Columns: {columns}
First 20 result rows: {rows[:20]}"""
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        explanation = (response.text or "").strip()
        return explanation or fallback
    except Exception:
        return fallback
