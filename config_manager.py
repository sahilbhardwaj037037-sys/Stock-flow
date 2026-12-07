"""
Database configuration manager for Stock Flow.
- From source: uses config.py when available (and falls back to config.json).
- From packaged .app: reads and saves ~/Library/Application Support/StockFlow/config.json.
"""

import json

from app_paths import get_user_config_path, is_frozen

DEFAULT_DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "stockflow_db",
}

_active_config: dict | None = None


def load_user_config() -> dict | None:
    """Load config.json from the user's Application Support folder, or None."""
    path = get_user_config_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        return {
            "host": str(data.get("host", "localhost")),
            "port": int(data.get("port", 3306)),
            "user": str(data.get("user", "root")),
            "password": str(data.get("password", "")),
            "database": str(data.get("database", "stockflow_db")),
        }
    except (OSError, ValueError, TypeError):
        return None


def save_user_config(cfg: dict) -> None:
    """Persist database settings to config.json and set as active."""
    global _active_config
    clean = {
        "host": str(cfg["host"]).strip(),
        "port": int(cfg["port"]),
        "user": str(cfg["user"]).strip(),
        "password": str(cfg["password"]),
        "database": str(cfg["database"]).strip(),
    }
    path = get_user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    _active_config = clean


def set_active_config(cfg: dict | None) -> None:
    """Override the active in-memory config (or None to clear)."""
    global _active_config
    _active_config = dict(cfg) if cfg is not None else None


def get_db_config() -> dict:
    """
    Return the active MySQL config dict.
    When running from source, reads config.DB_CONFIG if no override is active.
    When packaged, reads config.json (or DEFAULT_DB_CONFIG if not yet created).
    """
    if _active_config is not None:
        return dict(_active_config)

    if not is_frozen():
        try:
            import config
            return dict(config.DB_CONFIG)
        except ImportError:
            pass

    saved = load_user_config()
    if saved is not None:
        return saved
    return dict(DEFAULT_DB_CONFIG)


def has_configured_source() -> bool:
    """Return True if either source config.py or user config.json exists."""
    if _active_config is not None:
        return True
    if not is_frozen():
        try:
            import config  # noqa: F401
            return True
        except ImportError:
            pass
    return get_user_config_path().is_file()
