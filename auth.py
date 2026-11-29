"""
Authentication module for Stock Flow.
Handles password hashing (PBKDF2-HMAC-SHA256 + random salt),
input validation, user registration, and login verification.
"""

import hashlib
import hmac
import secrets

from db import DatabaseError, execute_query, fetch_one


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """
    Hash a plain-text password with a random 16-byte hex salt.
    Returns (password_hash_hex, salt_hex).
    """
    if salt is None:
        salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return derived.hex(), salt


def verify_password(password: str, stored_hash: str, salt: str) -> bool:
    """Verify a plain-text password against a stored hash and salt."""
    candidate_hash, _ = hash_password(password, salt)
    return hmac.compare_digest(candidate_hash, stored_hash)


def validate_signup(
    full_name: str, username: str, password: str, confirm_password: str
) -> tuple[bool, str]:
    """Validate signup form fields before touching the database."""
    if not full_name.strip():
        return False, "Please enter your full name."
    if not username.strip():
        return False, "Please enter a username."
    if " " in username.strip():
        return False, "Username cannot contain spaces."
    if not password:
        return False, "Please enter a password."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if password != confirm_password:
        return False, "Passwords do not match."
    return True, ""


def register_user(
    full_name: str, username: str, password: str, confirm_password: str
) -> tuple[bool, dict | str]:
    """
    Register a new user in stockflow_db.
    Returns (True, user_dict) on success, or (False, error_message) on failure.
    """
    clean_name = full_name.strip()
    clean_username = username.strip()

    ok, err_msg = validate_signup(clean_name, clean_username, password, confirm_password)
    if not ok:
        return False, err_msg

    try:
        # Check if username is already taken
        existing = fetch_one(
            "SELECT id FROM users WHERE username = %s",
            (clean_username,),
        )
        if existing is not None:
            return False, f"Username '{clean_username}' is already taken."

        password_hash, salt = hash_password(password)
        user_id = execute_query(
            """
            INSERT INTO users (full_name, username, password_hash, salt)
            VALUES (%s, %s, %s, %s)
            """,
            (clean_name, clean_username, password_hash, salt),
        )
        return True, {
            "id": user_id,
            "full_name": clean_name,
            "username": clean_username,
        }
    except DatabaseError as err:
        return False, f"Database error: {err}"


def authenticate_user(username: str, password: str) -> tuple[bool, dict | str]:
    """
    Verify login credentials against the users table.
    Returns (True, user_dict) on success, or (False, error_message) on failure.
    """
    clean_username = username.strip()
    if not clean_username:
        return False, "Please enter your username."
    if not password:
        return False, "Please enter your password."

    try:
        user = fetch_one(
            "SELECT id, full_name, username, password_hash, salt FROM users WHERE username = %s",
            (clean_username,),
        )
        if user is None:
            return False, "Invalid username or password."

        if not verify_password(password, user["password_hash"], user["salt"]):
            return False, "Invalid username or password."

        return True, {
            "id": user["id"],
            "full_name": user["full_name"],
            "username": user["username"],
        }
    except DatabaseError as err:
        return False, f"Database error: {err}"
