"""
Cross-platform database initializer for Stock Flow.
Creates the database, tables, constraints, and sample data from schema.sql
using mysql-connector-python and config.py.
Safe to run multiple times: never drops or overwrites existing data.
"""

from pathlib import Path
import sys

import mysql.connector
from mysql.connector import Error


def load_config():
    try:
        from config import DB_CONFIG
        return DB_CONFIG
    except ImportError:
        print(
            "[ERROR] config.py not found.\n"
            "Copy config.example.py to config.py and set your MySQL password first."
        )
        sys.exit(1)


def run_setup() -> int:
    db_config = load_config()
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    if not schema_path.is_file():
        print(f"[ERROR] schema.sql not found at: {schema_path}")
        return 1

    sql_text = schema_path.read_text(encoding="utf-8")
    target_db = db_config.get("database", "stockflow_db")
    if target_db != "stockflow_db":
        sql_text = sql_text.replace("stockflow_db", target_db)

    # Strip '--' comment lines and split into individual SQL statements
    lines = [
        line for line in sql_text.splitlines() if not line.strip().startswith("--")
    ]
    statements = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]

    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(
            host=db_config["host"],
            port=db_config.get("port", 3306),
            user=db_config["user"],
            password=db_config["password"],
        )
        cursor = conn.cursor()
        for stmt in statements:
            cursor.execute(stmt)
        conn.commit()
        print(f"[OK] Database '{target_db}' and tables are ready.")
        return 0
    except Error as err:
        print(f"[ERROR] MySQL setup failed: {err.msg}")
        return 1
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    sys.exit(run_setup())
