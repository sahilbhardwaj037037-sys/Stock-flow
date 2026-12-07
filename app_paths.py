"""
Cross-platform path and environment helpers for Stock Flow.
Supports running from source and from a PyInstaller-packaged .app (sys._MEIPASS).
"""

from pathlib import Path
import sys

APP_NAME = "Stock Flow"
APP_TAGLINE = "Track. Manage. Flow."


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller bundle."""
    return bool(getattr(sys, "frozen", False))


def resource_path(relative_path: str) -> Path:
    """Resolve a bundled resource path in both source and PyInstaller builds."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent
    return base / relative_path


def get_user_config_path() -> Path:
    """Return the per-user config.json path for packaged builds."""
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "StockFlow" / "config.json"
    return Path.home() / ".stockflow" / "config.json"
