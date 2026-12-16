"""Gemini-backed SQL generation helpers."""

import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")


def build_prompt(question: str, schema_text: str, history_text: str = "") -> str:
    """Build a constrained prompt for generating a read-only SQLite query."""
    history_instructions = ""
    if history_text:
        history_instructions = f"""
Conversation history (use only when relevant to the new question):
{history_text}
If the new question refers to earlier results (for example: those, them, their,
the first one, instead, also, only, or same), treat it as a follow-up and build
on the previous SQL. If the question is unrelated, ignore the history.
Always return exactly one complete, standalone SELECT query.
"""
    return f"""You are a SQLite expert. Write ONE read-only SELECT query.
Use only the tables and columns in the schema provided.
Return ONLY the SQL, no explanation, no markdown.
If the question cannot be answered from this schema, return exactly: CANNOT_ANSWER
Never write INSERT, UPDATE, DELETE, DROP, or any other change.
Answer exactly what is asked. For "how many" or "count" questions, use COUNT
and return a single number, not a list of rows.
Do not add LIMIT unless the question asks for a top N, a specific number of
rows, or "the first/last few". Never use LIMIT 1 to answer a counting question.
For follow-ups like "the first one", take the name from the first row of the
previous result and use it in a WHERE filter.
Add a sensible LIMIT when the user asks for "top" or "best".
When the question asks about top, most, best, or how many, include the measured
value (a count or sum) as a second result column after the name column, using
a clear alias such as album_count or total_sales.

Schema:
{schema_text}
{history_instructions}

Question:
{question}"""


def clean_sql(text: str) -> str:
    """Remove surrounding whitespace and an optional Markdown code fence."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        first_newline = cleaned.find("\n")
        if first_newline != -1:
            cleaned = cleaned[first_newline + 1 :]
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3]
    return cleaned.strip()


def generate_sql(question: str, schema_text: str, history_text: str = "") -> str:
    """Generate SQL with Gemini and clean the returned text."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set")
    if not GEMINI_MODEL:
        raise ValueError("GEMINI_MODEL is not set")

    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=build_prompt(question, schema_text, history_text),
    )
    return clean_sql(response.text or "")
