"""
Centralized UI theme for Stock Flow.
All colors, fonts, spacing, ttk widget styles, and the reusable ThemedButton
are defined here.
"""

import tkinter as tk
from tkinter import ttk

# Color palette
COLORS = {
    "bg": "#F4F7FA",
    "card": "#FFFFFF",
    "primary": "#0F766E",
    "hover": "#115E59",
    "accent": "#14B8A6",
    "text": "#1F2937",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "success": "#15803D",
    "warning": "#B45309",
    "danger": "#DC2626",
}

# Typography
FONT_FAMILY = "Segoe UI"
FONT_TITLE = (FONT_FAMILY, 20, "bold")
FONT_HEADING = (FONT_FAMILY, 14, "bold")
FONT_SUBHEADING = (FONT_FAMILY, 11, "bold")
FONT_BODY = (FONT_FAMILY, 10)
FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
FONT_SMALL = (FONT_FAMILY, 9)

# Generous spacing constants (in pixels)
SPACING = {
    "xs": 4,
    "sm": 8,
    "md": 16,
    "lg": 24,
    "xl": 32,
}


class ThemedButton(tk.Frame):
    """
    Reusable cross-platform button built with Frame + Label so custom colors
    render reliably on macOS (light & dark mode), Windows, and Linux.
    Supports hover, keyboard focus ring, and Enter/Space activation.
    """

    VARIANTS = {
        "primary": {
            "bg": COLORS["primary"],
            "hover": COLORS["hover"],
            "fg": "#FFFFFF",
        },
        "secondary": {
            "bg": COLORS["border"],
            "hover": "#CBD5E1",
            "fg": COLORS["text"],
        },
        "danger": {
            "bg": COLORS["danger"],
            "hover": "#B91C1C",
            "fg": "#FFFFFF",
        },
        "sidebar": {
            "bg": COLORS["card"],
            "hover": COLORS["bg"],
            "fg": COLORS["text"],
        },
        "sidebar_active": {
            "bg": COLORS["primary"],
            "hover": COLORS["hover"],
            "fg": "#FFFFFF",
        },
    }

    def __init__(
        self,
        master: tk.Misc,
        text: str,
        command=None,
        variant: str = "primary",
        padx: int = 20,
        pady: int = 10,
        font=FONT_BODY_BOLD,
        anchor: str = "center",
    ):
        self._command = command
        self._enabled = True
        self._variant = variant
        self._hover_job: str | None = None
        palette = self.VARIANTS.get(variant, self.VARIANTS["primary"])
        self._bg = palette["bg"]
        self._hover_bg = palette["hover"]
        self._fg = palette["fg"]
        self._current_bg = self._bg

        parent_bg = master.cget("bg") if "bg" in master.keys() else COLORS["card"]
        super().__init__(
            master,
            bg=parent_bg,
            highlightthickness=2,
            highlightbackground=parent_bg,
            highlightcolor=COLORS["accent"],
            takefocus=1,
            cursor="hand2",
        )
        self._parent_bg = parent_bg

        self.label = tk.Label(
            self,
            text=text,
            bg=self._bg,
            fg=self._fg,
            font=font,
            padx=padx,
            pady=pady,
            anchor=anchor,
            cursor="hand2",
        )
        self.label.pack(fill="both", expand=True)

        for widget in (self, self.label):
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<Button-1>", self._on_click)

        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", self._on_key_activate)
        self.bind("<space>", self._on_key_activate)
        self.bind("<Destroy>", lambda _e: self._cancel_hover_anim(), add="+")

    def _cancel_hover_anim(self) -> None:
        if self._hover_job is not None:
            try:
                self.after_cancel(self._hover_job)
            except tk.TclError:
                pass
            self._hover_job = None

    def _animate_bg(self, target_hex: str, step: int = 1, steps: int = 8) -> None:
        self._cancel_hover_anim()
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        start_hex = self._current_bg.lstrip("#")
        end_hex = target_hex.lstrip("#")
        t = 1.0 - (1.0 - step / steps) ** 3
        r1, g1, b1 = int(start_hex[0:2], 16), int(start_hex[2:4], 16), int(start_hex[4:6], 16)
        r2, g2, b2 = int(end_hex[0:2], 16), int(end_hex[2:4], 16), int(end_hex[4:6], 16)
        color = f"#{int(r1 + (r2 - r1) * t):02x}{int(g1 + (g2 - g1) * t):02x}{int(b1 + (b2 - b1) * t):02x}"
        self._current_bg = color
        self.label.configure(bg=color)
        if step < steps:
            self._hover_job = self.after(18, lambda: self._animate_bg(target_hex, step + 1, steps))

    def _on_enter(self, _event=None) -> None:
        if self._enabled:
            self._animate_bg(self._hover_bg)

    def _on_leave(self, _event=None) -> None:
        if self._enabled:
            self._animate_bg(self._bg)

    def _on_focus_in(self, _event=None) -> None:
        self.configure(highlightbackground=COLORS["accent"])

    def _on_focus_out(self, _event=None) -> None:
        self.configure(highlightbackground=self._parent_bg)

    def _on_click(self, _event=None) -> None:
        self.focus_set()
        self.invoke()

    def _on_key_activate(self, _event=None) -> None:
        self.invoke()

    def invoke(self) -> None:
        """Trigger the button command if enabled."""
        if self._enabled and self._command is not None:
            self._command()

    def set_text(self, text: str) -> None:
        """Update the button label text."""
        self.label.configure(text=text)

    def set_variant(self, variant: str) -> None:
        """Switch button visual variant (e.g. 'sidebar' <-> 'sidebar_active')."""
        self._cancel_hover_anim()
        self._variant = variant
        palette = self.VARIANTS.get(variant, self.VARIANTS["primary"])
        self._bg = palette["bg"]
        self._hover_bg = palette["hover"]
        self._fg = palette["fg"]
        self._current_bg = self._bg
        if self._enabled:
            self.label.configure(bg=self._bg, fg=self._fg)

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable the button."""
        self._enabled = enabled
        if enabled:
            self.label.configure(bg=self._bg, fg=self._fg, cursor="hand2")
            self.configure(cursor="hand2", takefocus=1)
        else:
            self.label.configure(bg=COLORS["border"], fg=COLORS["muted"], cursor="")
            self.configure(cursor="", takefocus=0)


def apply_theme(root: tk.Tk) -> ttk.Style:
    """
    Configure global ttk styles and root window background.
    Explicitly sets light-surface and dark-text colors so widgets stay
    readable on macOS in both Light and Dark system appearance.
    """
    root.configure(bg=COLORS["bg"])

    # Ensure Combobox dropdown listboxes stay dark-on-white in macOS Dark Mode
    root.option_add("*TCombobox*Listbox.background", "#FFFFFF")
    root.option_add("*TCombobox*Listbox.foreground", COLORS["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", COLORS["primary"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")

    style = ttk.Style(root)
    style.theme_use("clam")

    # Frames & Labels
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"], relief="flat")
    style.configure(
        "TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=FONT_BODY,
    )
    style.configure(
        "Card.TLabel",
        background=COLORS["card"],
        foreground=COLORS["text"],
        font=FONT_BODY,
    )
    style.configure(
        "Title.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=FONT_TITLE,
    )
    style.configure(
        "Muted.TLabel",
        background=COLORS["card"],
        foreground=COLORS["muted"],
        font=FONT_SMALL,
    )

    # Entry & Combobox (explicit colors for macOS Dark Mode readability)
    style.configure(
        "TEntry",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text"],
        insertcolor=COLORS["text"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["accent"],
        darkcolor=COLORS["border"],
        padding=8,
    )
    style.configure(
        "TCombobox",
        fieldbackground="#FFFFFF",
        background="#FFFFFF",
        foreground=COLORS["text"],
        arrowcolor=COLORS["text"],
        bordercolor=COLORS["border"],
        padding=6,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#FFFFFF")],
        foreground=[("readonly", COLORS["text"])],
        selectbackground=[("readonly", "#FFFFFF")],
        selectforeground=[("readonly", COLORS["text"])],
    )

    # Treeview tables
    style.configure(
        "Treeview",
        background="#FFFFFF",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text"],
        rowheight=32,
        bordercolor=COLORS["border"],
        font=FONT_BODY,
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=FONT_BODY_BOLD,
        relief="flat",
        padding=(8, 8),
    )
    style.map(
        "Treeview.Heading",
        background=[("active", COLORS["border"])],
    )
    style.map(
        "Treeview",
        background=[("selected", COLORS["primary"])],
        foreground=[("selected", "#FFFFFF")],
    )

    return style
