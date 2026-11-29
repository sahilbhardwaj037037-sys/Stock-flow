"""
Entry point for Stock Flow.
Supports `--test-db` for CLI connection verification or launches the GUI.
"""

import sys
import tkinter as tk

from config import APP_NAME
from db import test_connection
from theme import apply_theme
from ui.animations import fade_in_window
from ui.auth_view import AuthView
from ui.logo_helper import load_logo_image
from ui.main_shell import MainShell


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
    """Main application controller managing Auth and MainShell views."""

    def __init__(self, root: tk.Tk):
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
        self.show_auth()

    def _clear_view(self) -> None:
        if self.active_view is not None:
            self.active_view.destroy()
            self.active_view = None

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
