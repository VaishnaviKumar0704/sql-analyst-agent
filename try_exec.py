from core.schema import get_schema, schema_to_prompt
from core.llm import generate_sql
from core.executor import run_query

schema = schema_to_prompt(get_schema("data/chinook.db"))
question = "Which 5 artists have the most albums?"

sql = generate_sql(question, schema)
result = run_query(sql)

print("SQL:", result["sql"])
print("OK:", result["ok"], "| rows:", result["row_count"], "| ms:", result["elapsed_ms"])
print("Columns:", result["columns"])
for row in result["rows"]:
    print(row)