"""Small in-memory history of recent question and answer turns."""


class Conversation:
    """Store up to three query turns for follow-up questions."""

    def __init__(self):
        self._turns = []

    def add_turn(self, question, sql, columns, rows):
        """Append a turn, retaining only its first five result rows."""
        self._turns.append({
            "question": question,
            "sql": sql,
            "columns": list(columns),
            "rows": [list(row) for row in rows[:5]],
        })
        self._turns = self._turns[-3:]

    def get_history(self):
        """Return stored turns in chronological order."""
        return list(self._turns)

    def clear(self):
        """Remove all stored turns."""
        self._turns.clear()

    def format_for_prompt(self):
        """Format stored turns as plain text for a language model prompt."""
        formatted = []
        for index, turn in enumerate(self._turns, start=1):
            formatted.extend((
                f"Previous question {index}: {turn['question']}",
                f"SQL: {turn['sql']}",
                f"Result columns: {turn['columns']}",
                f"First rows: {turn['rows']}",
            ))
        return "\n".join(formatted)
