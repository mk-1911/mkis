
import re
import sqlparse

from database import get_connection


ALLOWED_STARTS = {"SELECT", "WITH", "VALUES", "SHOW", "EXPLAIN"}
ALLOWED_TYPES = {"SELECT", "UNKNOWN"}


def run_sql_script(script):
    if not script or not script.strip():
        raise ValueError("Enter a SQL script first.")

    statements = [
        item.strip()
        for item in sqlparse.split(script)
        if item.strip()
    ]

    if not statements:
        raise ValueError("No SQL statements found.")

    if len(statements) > 20:
        raise ValueError("Maximum 20 statements per script.")

    results = []

    with get_connection(readonly=True) as conn:
        for statement in statements:
            parsed = sqlparse.parse(statement)

            if len(parsed) != 1:
                raise ValueError("Invalid SQL statement.")

            cleaned = sqlparse.format(
                statement,
                strip_comments=True,
            ).lstrip()

            match = re.match(r"([A-Za-z]+)", cleaned)

            if not match:
                raise ValueError("Invalid SQL statement.")

            first_keyword = match.group(1).upper()
            statement_type = parsed[0].get_type().upper()

            if first_keyword not in ALLOWED_STARTS:
                raise ValueError(
                    "Only SELECT, WITH, VALUES, SHOW and EXPLAIN are allowed."
                )

            if first_keyword == "WITH" and statement_type != "SELECT":
                raise ValueError("Only read-only WITH queries are allowed.")

            if first_keyword == "SELECT" and statement_type != "SELECT":
                raise ValueError("Invalid SELECT statement.")

            cursor = conn.execute(statement)

            if cursor.description:
                rows = cursor.fetchall()

                results.append({
                    "columns": [column.name for column in cursor.description],
                    "rows": [
                        {
                            key: (
                                value.isoformat()
                                if hasattr(value, "isoformat")
                                else float(value)
                                if value.__class__.__name__ == "Decimal"
                                else value.hex()
                                if isinstance(value, memoryview)
                                else value
                            )
                            for key, value in row.items()
                        }
                        for row in rows
                    ],
                    "row_count": len(rows),
                })
            else:
                results.append({
                    "columns": [],
                    "rows": [],
                    "row_count": 0,
                })

    return results
