import pytest

from core.guard import validate_sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM Track",
        "SELECT Track.Name FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId",
        "WITH tracks AS (SELECT Name FROM Track) SELECT Name FROM tracks",
        "select 1",
        "SELECT 1;",
        "SELECT * FROM Track WHERE Name = 'Drop the Bass'",
    ],
)
def test_allows_read_only_queries(sql):
    allowed, result = validate_sql(sql)
    assert allowed is True
    assert result


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE Artist",
        "DELETE FROM Track",
        "UPDATE Customer SET Name = 'x'",
        "INSERT INTO Track (Name) VALUES ('x')",
        "SELECT 1; DROP TABLE Artist",
        "select 1 /* hi */; delete from Track",
        "PRAGMA table_info(Track)",
        "ATTACH DATABASE 'other.db' AS other",
        "",
        "   ",
    ],
)
def test_blocks_unsafe_or_empty_queries(sql):
    allowed, reason = validate_sql(sql)
    assert allowed is False
    assert reason.startswith("Blocked:")
