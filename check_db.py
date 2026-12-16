import sqlite3
from pathlib import Path

database_path = Path(__file__).parent / "data" / "chinook.db"

with sqlite3.connect(database_path) as connection:
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    for (table_name,) in tables:
        row_count = connection.execute(
            f'SELECT COUNT(*) FROM "{table_name}"'
        ).fetchone()[0]
        print(f"{table_name}: {row_count}")
