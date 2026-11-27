
from datetime import date, datetime
from decimal import Decimal

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from flask import current_app


def get_connection(readonly=True):
    conn = psycopg.connect(
        sslmode="require",
        host=current_app.config["DB_HOST"],
        port=current_app.config["DB_PORT"],
        dbname=current_app.config["DB_NAME"],
        user=current_app.config["DB_USER"],
        password=current_app.config["DB_PASSWORD"],
        row_factory=dict_row,
        connect_timeout=15,
    )

    if readonly:
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '15s'")

    return conn


def json_value(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, memoryview):
        return value.tobytes().hex()

    if isinstance(value, bytes):
        return value.hex()

    return value


def get_tables():
    schema = current_app.config["DB_SCHEMA"]

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """,
            (schema,),
        ).fetchall()

    return [row["table_name"] for row in rows]


def get_table_counts():
    schema = current_app.config["DB_SCHEMA"]
    tables = get_tables()
    counts = {}

    with get_connection() as conn:
        for table_name in tables:
            query = sql.SQL(
                "SELECT COUNT(*) AS total FROM {}.{}"
            ).format(
                sql.Identifier(schema),
                sql.Identifier(table_name),
            )

            result = conn.execute(query).fetchone()
            counts[table_name] = result["total"]

    return counts


def get_table_data(
    table_name,
    page=1,
    per_page=25,
    search="",
):
    schema = current_app.config["DB_SCHEMA"]

    if table_name not in get_tables():
        raise ValueError("Unknown table.")

    page = max(1, int(page))
    per_page = max(1, min(int(per_page), 100))
    offset = (page - 1) * per_page

    table_identifier = sql.SQL("{}.{}").format(
        sql.Identifier(schema),
        sql.Identifier(table_name),
    )

    where_clause = sql.SQL("")
    search_params = []

    if search:
        where_clause = sql.SQL(
            "WHERE row_to_json(t)::text ILIKE %s"
        )
        search_params.append(f"%{search}%")

    with get_connection() as conn:
        count_query = sql.SQL(
            """
            SELECT COUNT(*) AS total
            FROM {} AS t
            {}
            """
        ).format(table_identifier, where_clause)

        total = conn.execute(
            count_query,
            search_params,
        ).fetchone()["total"]

        data_query = sql.SQL(
            """
            SELECT *
            FROM {} AS t
            {}
            ORDER BY 1
            LIMIT %s OFFSET %s
            """
        ).format(table_identifier, where_clause)

        rows = conn.execute(
            data_query,
            search_params + [per_page, offset],
        ).fetchall()

        columns = conn.execute(
            """
            SELECT
                column_name,
                data_type,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (schema, table_name),
        ).fetchall()

    formatted_rows = [
        {
            key: json_value(value)
            for key, value in row.items()
        }
        for row in rows
    ]

    pages = max(1, (total + per_page - 1) // per_page)

    return {
        "rows": formatted_rows,
        "columns": columns,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": pages,
    }


def get_schema_details():
    schema = current_app.config["DB_SCHEMA"]

    with get_connection() as conn:
        columns = conn.execute(
            """
            SELECT
                c.table_name,
                c.column_name,
                c.data_type,
                c.is_nullable,
                c.column_default,

                (pk.column_name IS NOT NULL) AS is_primary_key,

                (fk.column_name IS NOT NULL) AS is_foreign_key,

                fk.foreign_table_name,
                fk.foreign_column_name

            FROM information_schema.columns c

            LEFT JOIN (
                SELECT
                    kcu.table_name,
                    kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                   AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                  AND tc.table_schema = %s
            ) pk
                ON pk.table_name = c.table_name
               AND pk.column_name = c.column_name

            LEFT JOIN (
                SELECT
                    kcu.table_name,
                    kcu.column_name,
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                   AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                    ON ccu.constraint_name = tc.constraint_name
                   AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND tc.table_schema = %s
            ) fk
                ON fk.table_name = c.table_name
               AND fk.column_name = c.column_name

            WHERE c.table_schema = %s
            ORDER BY c.table_name, c.ordinal_position
            """,
            (schema, schema, schema),
        ).fetchall()

    tables = {}

    for column in columns:
        tables.setdefault(column["table_name"], []).append(column)

    return tables


def get_database_overview():
    counts = get_table_counts()

    return {
        "schema": current_app.config["DB_SCHEMA"],
        "tables": len(counts),
        "total_records": sum(counts.values()),
        "counts": counts,
    }
