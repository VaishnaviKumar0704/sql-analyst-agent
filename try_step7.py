from core.conversation import Conversation
from core.agent import ask

convo = Conversation()

questions = [
    "Which 5 artists have the most albums?",
    "Only show the top 3",
    "How many tracks does the first one have?",
    "What are the total sales by country? Top 5 only",
]

for q in questions:
    r = ask(q, convo)
    print("\nQ:", q)
    print("SQL:", r["sql"])
    print("OK:", r["ok"], "| rows:", r["row_count"], "| chart:", r["chart_type"])
    for row in r["rows"][:5]:
        print("  ", row)
    if not r["ok"]:
        print("Error:", r["error"])