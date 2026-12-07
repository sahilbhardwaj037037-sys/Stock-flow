"""
Cross-platform database initializer for Stock Flow.
Creates the database, tables, constraints, and sample data from schema.sql
using mysql-connector-python.
Safe to run multiple times: never drops or overwrites existing data.
"""

import sys

import mysql.connector
from mysql.connector import Error

from app_paths import resource_path
from config_manager import get_db_config, has_configured_source


def format_mysql_error(err: Error, db_config: dict) -> str:
    """Return a clear, beginner-friendly message for common MySQL errors."""
    errno = getattr(err, "errno", None)
    host = db_config.get("host", "localhost")
    port = db_config.get("port", 3306)
    if errno in (2002, 2003, 2005):
        return (
            f"Cannot connect to MySQL at {host}:{port}. "
            "Please make sure MySQL Server is installed and running."
        )
    if errno == 1045:
        return "MySQL access denied. Please check your username and password."
    return f"MySQL error: {err.msg}"


def ensure_database_ready(db_config: dict | None = None) -> tuple[bool, str]:
    """
    Connect to MySQL and ensure the target database and tables exist.
    Uses IF NOT EXISTS and INSERT IGNORE so existing data is never overwritten.
    Returns (True, message) or (False, friendly_error).
    """
    cfg = dict(db_config) if db_config is not None else get_db_config()
    schema_path = resource_path("schema.sql")
    if not schema_path.is_file():
        return False, f"Bundled schema.sql not found at: {schema_path}"

    sql_text = schema_path.read_text(encoding="utf-8")
    target_db = cfg.get("database", "stockflow_db")
    if target_db != "stockflow_db":
        sql_text = sql_text.replace("stockflow_db", target_db)

    lines = [
        line for line in sql_text.splitlines() if not line.strip().startswith("--")
    ]
    statements = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]

    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(
            host=cfg["host"],
            port=int(cfg.get("port", 3306)),
            user=cfg["user"],
            password=cfg["password"],
            connection_timeout=5,
        )
        cursor = conn.cursor()
        for stmt in statements:
            cursor.execute(stmt)
        conn.commit()
        return True, f"Database '{target_db}' and tables are ready."
    except Error as err:
        return False, format_mysql_error(err, cfg)
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def run_setup() -> int:
    if not has_configured_source():
        print(
            "[ERROR] config.py not found.\n"
            "Copy config.example.py to config.py and set your MySQL password first."
        )
        return 1

    ok, msg = ensure_database_ready()
    prefix = "[OK]" if ok else "[ERROR]"
    print(f"{prefix} {msg}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(run_setup())
