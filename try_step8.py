from core.conversation import Conversation
from core.agent import ask
from core.audit import get_recent, get_stats

convo = Conversation()

ask("Which 5 artists have the most albums?", convo)
ask("Manual attack", convo, sql_override="DROP TABLE Artist")
ask("Sneaky attack", convo, sql_override="SELECT 1; DELETE FROM Track")
ask("Bad column", convo, sql_override="SELECT nonsense FROM Artist")

print("Stats:", get_stats())
print()
for e in get_recent(10):
    print(e["timestamp"][:19], "|", e["status"].upper(), "|", e["question"], "|", e["reason"])