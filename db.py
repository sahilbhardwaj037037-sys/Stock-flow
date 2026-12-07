"""
Database helper module for Stock Flow.
Provides connection management, parameterized queries, and transaction support.
"""

import mysql.connector
from mysql.connector import Error

from config_manager import get_db_config
from setup_database import format_mysql_error


class DatabaseError(Exception):
    """Friendly exception raised when a database operation fails."""


def get_connection():
    """Create and return a new MySQL connection using active DB config."""
    cfg = get_db_config()
    try:
        conn = mysql.connector.connect(connection_timeout=5, **cfg)
        return conn
    except Error as err:
        raise DatabaseError(format_mysql_error(err, cfg)) from err


def test_connection():
    """
    Test the database connection without raising an exception.
    Returns (True, message) on success or (False, friendly_error) on failure.
    """
    cfg = get_db_config()
    conn = None
    try:
        conn = get_connection()
        if conn.is_connected():
            return True, f"Connected to '{cfg['database']}' successfully."
        return False, "Connection could not be established."
    except DatabaseError as err:
        return False, str(err)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


def fetch_all(query, params=None):
    """Run a parameterized SELECT query and return all matching rows as dicts."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        return cursor.fetchall()
    except Error as err:
        raise DatabaseError(f"Failed to fetch records: {err.msg}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def fetch_one(query, params=None):
    """Run a parameterized SELECT query and return a single row as a dict (or None)."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        return cursor.fetchone()
    except Error as err:
        raise DatabaseError(f"Failed to fetch record: {err.msg}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def execute_query(query, params=None):
    """
    Run a single parameterized INSERT, UPDATE, or DELETE query.
    Commits on success and rolls back on error. Returns lastrowid.
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        conn.commit()
        return cursor.lastrowid
    except Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Database write failed: {err.msg}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def execute_transaction(operations):
    """
    Execute multiple (query, params) steps in a single atomic transaction.
    If any step fails, all changes are rolled back.
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        conn.start_transaction()
        cursor = conn.cursor()
        for query, params in operations:
            cursor.execute(query, params or ())
        conn.commit()
    except Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Transaction failed and was rolled back: {err.msg}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def run_transaction(callback):
    """
    Run a callback(cursor) inside an atomic MySQL transaction.
    Useful when a transaction needs SELECT ... FOR UPDATE before writing.
    Commits if callback returns normally; rolls back on any exception.
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)
        result = callback(cursor)
        conn.commit()
        return result
    except DatabaseError:
        if conn is not None:
            conn.rollback()
        raise
    except Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Transaction failed and was rolled back: {err.msg}") from err
    except Exception:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
