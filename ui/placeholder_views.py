"""
Placeholder pages for Step 3 (Dashboard, Stock In/Out, History).
These will be replaced in Steps 4 and 5.
"""

import tkinter as tk

from theme import COLORS, FONT_BODY, FONT_HEADING, FONT_SMALL, FONT_TITLE, SPACING


class PlaceholderPage(tk.Frame):
    """Simple themed placeholder card for upcoming sections."""

    def __init__(self, master: tk.Misc, title: str, subtitle: str, step_note: str):
        super().__init__(master, bg=COLORS["bg"])
        self._build(title, subtitle, step_note)

    def _build(self, title: str, subtitle: str, step_note: str) -> None:
        tk.Label(
            self,
            text=title,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=FONT_TITLE,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["xs"]))

        tk.Label(
            self,
            text=subtitle,
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["lg"]))

        card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["xl"],
            pady=SPACING["xl"],
        )
        card.pack(fill="x")

        tk.Label(
            card,
            text=step_note,
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        tk.Label(
            card,
            text="Use the sidebar to manage Products, Categories, and Suppliers in Step 3.",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x")
