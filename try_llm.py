from core.schema import get_schema, schema_to_prompt
from core.llm import generate_sql
from core.guard import validate_sql

schema = schema_to_prompt(get_schema("data/chinook.db"))
question = "Which 5 artists have the most albums?"

sql = generate_sql(question, schema)
print("AI wrote:", sql)
print("Guard says:", validate_sql(sql))