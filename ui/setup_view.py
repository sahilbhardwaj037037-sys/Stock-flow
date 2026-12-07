"""
First-run / Database Setup view for Stock Flow.
Shown when ~/Library/Application Support/StockFlow/config.json is missing
or when the MySQL connection fails on startup.
"""

import tkinter as tk
from tkinter import ttk

from app_paths import APP_NAME, get_user_config_path
from config_manager import DEFAULT_DB_CONFIG, save_user_config
from setup_database import ensure_database_ready
from theme import (
    COLORS,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_HEADING,
    FONT_SMALL,
    SPACING,
    ThemedButton,
)
from ui.logo_helper import load_logo_image


class SetupView(tk.Frame):
    """Themed MySQL connection setup screen with Test Connection + auto-save."""

    def __init__(
        self,
        master: tk.Misc,
        initial_config: dict | None = None,
        initial_error: str = "",
        on_setup_complete=None,
    ):
        super().__init__(master, bg=COLORS["bg"])
        self.on_setup_complete = on_setup_complete
        cfg = initial_config or dict(DEFAULT_DB_CONFIG)

        self.host_var = tk.StringVar(value=str(cfg.get("host", "localhost")))
        self.port_var = tk.StringVar(value=str(cfg.get("port", 3306)))
        self.user_var = tk.StringVar(value=str(cfg.get("user", "root")))
        self.pw_var = tk.StringVar(value=str(cfg.get("password", "")))
        self.db_var = tk.StringVar(value=str(cfg.get("database", "stockflow_db")))

        self._show_pw = False
        self._build_ui(initial_error)

    def _build_ui(self, initial_error: str) -> None:
        card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True)

        # Left panel matching AuthView branding
        left_bg = "#EEF6F5"
        left_panel = tk.Frame(card, bg=left_bg, width=300)
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)
        tk.Frame(left_panel, bg=COLORS["primary"], width=5).pack(side="left", fill="y")
        tk.Frame(left_panel, bg=COLORS["border"], width=1).pack(side="right", fill="y")

        self._logo_img = load_logo_image("logo_login.png", fallback="logo_trimmed.png")
        if self._logo_img is not None:
            tk.Label(left_panel, image=self._logo_img, bg=left_bg).place(
                relx=0.5, rely=0.44, anchor="center"
            )
        else:
            tk.Label(
                left_panel, text=APP_NAME, bg=left_bg, fg=COLORS["primary"], font=FONT_HEADING
            ).place(relx=0.5, rely=0.44, anchor="center")

        tk.Label(
            left_panel,
            text="First-Time MySQL Setup\nMake sure MySQL Server is running.",
            bg=left_bg,
            fg=COLORS["muted"],
            font=FONT_SMALL,
            justify="center",
        ).place(relx=0.5, rely=0.80, anchor="center")

        # Right panel: Connection form
        right = tk.Frame(card, bg=COLORS["card"], padx=SPACING["xl"], pady=SPACING["lg"])
        right.pack(side="right", fill="both", expand=True)

        tk.Label(
            right,
            text="Database Setup",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            right,
            text=f"Settings are saved to {get_user_config_path().name} after a successful test.",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x", pady=(SPACING["xs"], SPACING["md"]))

        # Host & Port side-by-side
        hp_row = tk.Frame(right, bg=COLORS["card"])
        hp_row.pack(fill="x", pady=(0, SPACING["sm"]))

        host_col = tk.Frame(hp_row, bg=COLORS["card"])
        host_col.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))
        tk.Label(
            host_col, text="Host *", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        host_entry = ttk.Entry(host_col, textvariable=self.host_var, font=FONT_BODY)
        host_entry.pack(fill="x", pady=(SPACING["xs"], 0))

        port_col = tk.Frame(hp_row, bg=COLORS["card"], width=100)
        port_col.pack(side="left")
        port_col.pack_propagate(False)
        tk.Label(
            port_col, text="Port *", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        port_entry = ttk.Entry(port_col, textvariable=self.port_var, font=FONT_BODY)
        port_entry.pack(fill="x", pady=(SPACING["xs"], 0))

        # User
        tk.Label(
            right, text="MySQL User *", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        user_entry = ttk.Entry(right, textvariable=self.user_var, font=FONT_BODY)
        user_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Password + Show/Hide
        pw_hdr = tk.Frame(right, bg=COLORS["card"])
        pw_hdr.pack(fill="x")
        tk.Label(
            pw_hdr, text="Password", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD
        ).pack(side="left")
        self._toggle_lbl = tk.Label(
            pw_hdr, text="Show", bg=COLORS["card"], fg=COLORS["primary"], font=FONT_SMALL, cursor="hand2"
        )
        self._toggle_lbl.pack(side="right")
        self._toggle_lbl.bind("<Button-1>", lambda _e: self._toggle_password())

        self._pw_entry = ttk.Entry(right, textvariable=self.pw_var, show="•", font=FONT_BODY)
        self._pw_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Database name
        tk.Label(
            right, text="Database Name *", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        db_entry = ttk.Entry(right, textvariable=self.db_var, font=FONT_BODY)
        db_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Status / error message
        self.status_var = tk.StringVar(value=initial_error)
        self.status_lbl = tk.Label(
            right,
            textvariable=self.status_var,
            bg=COLORS["card"],
            fg=COLORS["danger"] if initial_error else COLORS["muted"],
            font=FONT_SMALL,
            wraplength=390,
            justify="left",
            anchor="w",
        )
        self.status_lbl.pack(fill="x", pady=(0, SPACING["md"]))

        ThemedButton(
            right,
            text="Test Connection",
            variant="primary",
            command=self._handle_test_and_save,
        ).pack(fill="x")

        for entry in (host_entry, port_entry, user_entry, self._pw_entry, db_entry):
            entry.bind("<Return>", lambda _e: self._handle_test_and_save())

        host_entry.focus_set()

    def _toggle_password(self) -> None:
        self._show_pw = not self._show_pw
        self._pw_entry.configure(show="" if self._show_pw else "•")
        self._toggle_lbl.configure(text="Hide" if self._show_pw else "Show")

    def _handle_test_and_save(self) -> None:
        host = self.host_var.get().strip()
        user = self.user_var.get().strip()
        database = self.db_var.get().strip()
        port_raw = self.port_var.get().strip()

        if not host or not user or not database:
            self.status_lbl.configure(fg=COLORS["danger"])
            self.status_var.set("Host, MySQL User, and Database Name are required.")
            return

        try:
            port = int(port_raw)
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            self.status_lbl.configure(fg=COLORS["danger"])
            self.status_var.set("Port must be a number between 1 and 65535.")
            return

        cfg = {
            "host": host,
            "port": port,
            "user": user,
            "password": self.pw_var.get(),
            "database": database,
        }

        self.status_lbl.configure(fg=COLORS["muted"])
        self.status_var.set("Testing connection and checking database tables...")
        self.update_idletasks()

        ok, msg = ensure_database_ready(cfg)
        if not ok:
            self.status_lbl.configure(fg=COLORS["danger"])
            self.status_var.set(msg)
            return

        try:
            save_user_config(cfg)
        except OSError as err:
            self.status_lbl.configure(fg=COLORS["danger"])
            self.status_var.set(f"Connected, but could not save config.json: {err}")
            return

        self.status_lbl.configure(fg=COLORS["success"])
        self.status_var.set(f"{msg} Settings saved.")
        if self.on_setup_complete is not None:
            self.after(200, self.on_setup_complete)
