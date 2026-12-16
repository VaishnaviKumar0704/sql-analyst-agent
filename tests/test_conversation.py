from core.conversation import Conversation
from core.llm import build_prompt


def test_only_last_three_turns_are_kept():
    conversation = Conversation()
    for number in range(4):
        conversation.add_turn(f"Question {number}", f"SELECT {number}", [], [])

    history = conversation.get_history()
    assert len(history) == 3
    assert [turn["question"] for turn in history] == [
        "Question 1", "Question 2", "Question 3"
    ]


def test_turn_stores_only_first_five_rows():
    conversation = Conversation()
    rows = [[number] for number in range(8)]
    conversation.add_turn("Question", "SELECT value", ["value"], rows)

    assert conversation.get_history()[0]["rows"] == rows[:5]


def test_format_for_prompt_empty_then_mentions_sql():
    conversation = Conversation()
    assert conversation.format_for_prompt() == ""

    conversation.add_turn("Question", "SELECT 1", ["value"], [[1]])
    formatted = conversation.format_for_prompt()
    assert "SQL: SELECT 1" in formatted


def test_build_prompt_includes_nonempty_history_only_when_given():
    history = "Previous question 1: List artists\nSQL: SELECT Name FROM artists"

    assert history in build_prompt("Follow up", "schema", history)
    assert history not in build_prompt("A new question", "schema")


def test_build_prompt_mentions_count():
    assert "COUNT" in build_prompt("How many albums?", "schema")
