"""
Placeholder main window view for Step 2.
Displays the logged-in user's name and a Logout button.
Full dashboard and inventory views will replace this in Step 3+.
"""

import tkinter as tk

from config import APP_NAME, APP_TAGLINE
from theme import COLORS, FONT_BODY, FONT_HEADING, FONT_SMALL, FONT_TITLE, SPACING, ThemedButton


class MainPlaceholderView(tk.Frame):
    """Simple post-login screen showing the user's name and Logout action."""

    def __init__(self, master: tk.Misc, user: dict, on_logout):
        super().__init__(master, bg=COLORS["bg"])
        self.user = user
        self.on_logout = on_logout
        self._build_ui()

    def _build_ui(self) -> None:
        container = tk.Frame(self, bg=COLORS["bg"], padx=SPACING["xl"], pady=SPACING["xl"])
        container.pack(fill="both", expand=True)

        card = tk.Frame(
            container,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["xl"],
            pady=SPACING["xl"],
        )
        card.pack(fill="both", expand=True)

        tk.Label(
            card,
            text=APP_NAME,
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=FONT_TITLE,
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            card,
            text=APP_TAGLINE,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["lg"]))

        tk.Label(
            card,
            text=f"Welcome, {self.user['full_name']}!",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["xs"]))

        tk.Label(
            card,
            text=f"Signed in as @{self.user['username']}. Dashboard and inventory modules will be added in the next steps.",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            wraplength=460,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["xl"]))

        ThemedButton(
            card,
            text="Logout",
            command=self.on_logout,
        ).pack(anchor="w")
