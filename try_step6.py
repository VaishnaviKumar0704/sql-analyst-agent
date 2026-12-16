import webbrowser
from core.schema import get_schema, schema_to_prompt
from core.llm import generate_sql
from core.executor import run_query
from core.charts import choose_chart, build_figure
from core.explain import explain_result

schema = schema_to_prompt(get_schema("data/chinook.db"))
question = "Which 5 artists have the most albums?"

sql = generate_sql(question, schema)
result = run_query(sql)
print("SQL:", result["sql"])
print("Columns:", result["columns"])
for row in result["rows"]:
    print(row)

print("Chart type:", choose_chart(result["columns"], result["rows"], question))

fig = build_figure(result["columns"], result["rows"], question)
if fig:
    fig.write_html("chart.html")
    webbrowser.open("chart.html")

print("Explanation:", explain_result(question, result["sql"], result["columns"], result["rows"]))