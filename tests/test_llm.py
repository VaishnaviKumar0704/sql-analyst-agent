from core.llm import build_prompt, clean_sql


def test_build_prompt_includes_question_and_schema():
    question = "What are the top 5 artists?"
    schema_text = "Table artists (artists): ArtistId INTEGER, Name TEXT"

    prompt = build_prompt(question, schema_text)

    assert question in prompt
    assert schema_text in prompt


def test_clean_sql_removes_sql_code_fence():
    fenced_sql = "  ```sql\nSELECT name FROM artists;\n```  "

    assert clean_sql(fenced_sql) == "SELECT name FROM artists;"
