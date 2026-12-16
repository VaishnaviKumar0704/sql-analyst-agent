from core.charts import choose_chart


def test_two_column_ranking_uses_bar_chart():
    assert choose_chart(["artist_name", "album_count"], [["A", 3], ["B", 2]]) == "bar"


def test_month_column_uses_line_chart():
    rows = [["2025-01", 10], ["2025-02", 12]]
    assert choose_chart(["month", "sales"], rows) == "line"


def test_single_row_returns_no_chart():
    assert choose_chart(["artist_name", "album_count"], [["A", 3]]) is None


def test_empty_result_returns_no_chart():
    assert choose_chart(["artist_name", "album_count"], []) is None
