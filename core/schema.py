"""Read and format the Chinook SQLite schema."""

import sqlite3
from pathlib import Path


def _quote_identifier(identifier: str) -> str:
    """Quote a SQLite identifier for use in a query."""
    return '"' + identifier.replace('"', '""') + '"'


def get_schema(db_path) -> dict:
    """Return table columns, foreign keys, and row counts from a read-only DB."""
    database_uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    schema = {}

    with sqlite3.connect(database_uri, uri=True) as connection:
        tables = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()

        for (table_name,) in tables:
            quoted_table = _quote_identifier(table_name)
            columns = [
                {"name": row[1], "type": row[2], "primary_key": bool(row[5])}
                for row in connection.execute(
                    f"PRAGMA table_info({quoted_table})"
                ).fetchall()
            ]
            foreign_keys = [
                {
                    "column": row[3],
                    "table": row[2],
                    "referenced_column": row[4],
                }
                for row in connection.execute(
                    f"PRAGMA foreign_key_list({quoted_table})"
                ).fetchall()
            ]
            row_count = connection.execute(
                f"SELECT COUNT(*) FROM {quoted_table}"
            ).fetchone()[0]

            schema[table_name] = {
                "columns": columns,
                "foreign_keys": foreign_keys,
                "row_count": row_count,
            }

    return schema


def schema_to_prompt(schema: dict) -> str:
    """Format schema metadata as one compact line per table."""
    lines = []
    for table_name, table in schema.items():
        foreign_keys = {
            (key["column"], key["table"], key["referenced_column"])
            for key in table["foreign_keys"]
        }
        columns = []
        for column in table["columns"]:
            description = f'{column["name"]} {column["type"] or ""}'.rstrip()
            if column["primary_key"]:
                description += " PK"
            references = [
                f"{target_table}.{target_column}"
                for source_column, target_table, target_column in foreign_keys
                if source_column == column["name"]
            ]
            if references:
                description += " -> " + ", ".join(sorted(references))
            columns.append(description)
        lines.append(
            f"Table {table_name} ({table['row_count']} rows): "
            + ", ".join(columns)
        )
    return "\n".join(lines)
