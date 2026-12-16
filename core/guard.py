"""Small, conservative checks for read-only SQL statements."""

import re


_FORBIDDEN = re.compile(
    r"\b(?:INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|"
    r"ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|BEGIN|COMMIT|ROLLBACK|SAVEPOINT)\b",
    re.IGNORECASE,
)


def _remove_comments(sql: str) -> str:
    """Remove SQL line and block comments, preserving quoted string contents."""
    out = []
    i = 0
    in_string = False
    while i < len(sql):
        char = sql[i]
        if in_string:
            out.append(char)
            if char == "'":
                if i + 1 < len(sql) and sql[i + 1] == "'":
                    out.append("'")
                    i += 1
                else:
                    in_string = False
        elif char == "'":
            in_string = True
            out.append(char)
        elif sql.startswith("--", i):
            newline = sql.find("\n", i + 2)
            if newline == -1:
                break
            out.append(" ")
            i = newline - 1
        elif sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            if end == -1:
                break
            out.append(" ")
            i = end + 1
        else:
            out.append(char)
        i += 1
    return "".join(out)


def _outside_string(sql: str) -> str:
    """Replace single-quoted string contents so checks ignore their text."""
    out = []
    i = 0
    in_string = False
    while i < len(sql):
        char = sql[i]
        if char == "'":
            if in_string and i + 1 < len(sql) and sql[i + 1] == "'":
                out.extend("  ")
                i += 2
                continue
            in_string = not in_string
            out.append(" ")
        else:
            out.append(" " if in_string else char)
        i += 1
    return "".join(out)


def validate_sql(sql: str) -> tuple[bool, str]:
    """Return whether SQL is a single read-only SELECT or WITH statement."""
    cleaned = _remove_comments(sql).strip()
    if not cleaned:
        return False, "Blocked: empty query"

    visible = _outside_string(cleaned)
    semicolons = [i for i, char in enumerate(visible) if char == ";"]
    if semicolons:
        if len(semicolons) != 1 or visible[semicolons[0] + 1 :].strip():
            return False, "Blocked: multiple statements"
        cleaned = cleaned[: semicolons[0]].rstrip()
        visible = _outside_string(cleaned)

    if not re.match(r"^(?:SELECT|WITH)\b", visible.lstrip(), re.IGNORECASE):
        return False, "Blocked: only SELECT queries are allowed"
    if _FORBIDDEN.search(visible):
        return False, "Blocked: query contains a forbidden SQL operation"
    return True, cleaned
