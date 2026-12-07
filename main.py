"""
Entry point for Stock Flow.
Supports `--test-db` for CLI connection verification or launches the GUI.
On startup, checks database config and auto-creates missing tables from schema.sql,
or opens the first-run SetupView if config is missing or MySQL is unreachable.
"""

import sys
import tkinter as tk

from app_paths import APP_NAME
from config_manager import get_db_config, has_configured_source
from db import test_connection
from setup_database import ensure_database_ready
from theme import apply_theme
from ui.animations import fade_in_window
from ui.auth_view import AuthView
from ui.logo_helper import load_logo_image
from ui.main_shell import MainShell
from ui.setup_view import SetupView


def run_connection_check() -> int:
    """Print the MySQL connection status to the terminal."""
    ok, message = test_connection()
    prefix = "[OK]" if ok else "[ERROR]"
    print(f"{prefix} {message}")
    return 0 if ok else 1


def center_window(root: tk.Tk, width: int, height: int) -> None:
    """Center a Tkinter window on the user's screen."""
    root.update_idletasks()
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = max(0, (screen_w - width) // 2)
    y = max(0, (screen_h - height) // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")


class StockFlowApp:
    """Main application controller managing Setup, Auth, and MainShell views."""

    def __init__(self, root: tk.Tk, skip_startup_check: bool = False):
        self.root = root
        self.root.title(APP_NAME)
        apply_theme(self.root)

        self._icon_img = load_logo_image("logo_icon.png", fallback="logo_trimmed.png")
        if self._icon_img is not None:
            try:
                self.root.iconphoto(True, self._icon_img)
            except tk.TclError:
                pass

        self.active_view = None
        if skip_startup_check:
            self.show_auth()
        else:
            self._check_startup_db()

    def _clear_view(self) -> None:
        if self.active_view is not None:
            self.active_view.destroy()
            self.active_view = None

    def _check_startup_db(self) -> None:
        """Ensure DB config exists and schema is initialized before showing Login."""
        if not has_configured_source():
            self.show_setup(
                initial_error="Welcome! Enter your MySQL details and click Test Connection."
            )
            return

        cfg = get_db_config()
        ok, msg = ensure_database_ready(cfg)
        if not ok:
            self.show_setup(initial_config=cfg, initial_error=msg)
            return

        self.show_auth()

    def show_setup(
        self, initial_config: dict | None = None, initial_error: str = ""
    ) -> None:
        self._clear_view()
        self.root.title(f"{APP_NAME} — Database Setup")
        self.root.minsize(760, 480)
        self.root.resizable(False, False)
        center_window(self.root, 760, 480)
        self.active_view = SetupView(
            self.root,
            initial_config=initial_config,
            initial_error=initial_error,
            on_setup_complete=self.show_auth,
        )
        self.active_view.pack(fill="both", expand=True)

    def show_auth(self) -> None:
        self._clear_view()
        self.root.title(APP_NAME)
        self.root.minsize(780, 480)
        self.root.resizable(False, False)
        center_window(self.root, 780, 480)
        self.active_view = AuthView(self.root, on_login_success=self.show_main)
        self.active_view.pack(fill="both", expand=True)

    def show_main(self, user: dict) -> None:
        self._clear_view()
        self.root.title(f"{APP_NAME} — {user['full_name']}")
        self.root.resizable(True, True)
        self.root.minsize(980, 620)
        center_window(self.root, 1140, 700)
        self.active_view = MainShell(
            self.root, user=user, on_logout=self.show_auth
        )
        self.active_view.pack(fill="both", expand=True)


def launch_app() -> None:
    root = tk.Tk()
    StockFlowApp(root)
    fade_in_window(root)
    root.mainloop()


if __name__ == "__main__":
    if "--test-db" in sys.argv:
        sys.exit(run_connection_check())
    launch_app()
