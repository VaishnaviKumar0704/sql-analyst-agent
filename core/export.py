"""CSV export helpers."""

import csv
import io


def result_to_csv(columns, rows):
    """Serialize query results as Excel-friendly UTF-8 CSV."""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([
            "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value
            for value in row
        ])
    return output.getvalue().encode("utf-8-sig")
