"""
Main application shell for Stock Flow.
Provides the left sidebar navigation and switches pages inside the same window.
"""

import tkinter as tk

from config import APP_NAME, APP_TAGLINE
from theme import (
    COLORS,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_TITLE,
    SPACING,
    ThemedButton,
)
from ui.animations import AnimationTracker
from ui.categories_view import CategoriesView
from ui.dashboard_view import DashboardView
from ui.history_view import HistoryView
from ui.products_view import ProductsView
from ui.stock_view import StockView
from ui.suppliers_view import SuppliersView


class MainShell(tk.Frame):
    """Main authenticated workspace with left sidebar and active page area."""

    NAV_ITEMS = [
        ("dashboard", "Dashboard"),
        ("products", "Products"),
        ("categories", "Categories"),
        ("suppliers", "Suppliers"),
        ("stock", "Stock In/Out"),
        ("history", "History"),
    ]

    def __init__(self, master: tk.Misc, user: dict, on_logout):
        super().__init__(master, bg=COLORS["bg"])
        self.user = user
        self.on_logout = on_logout
        self.nav_buttons: dict[str, ThemedButton] = {}
        self.pages: dict[str, tk.Frame] = {}
        self.active_key: str | None = None
        self.anim = AnimationTracker(self)
        self._indicator_y: float | None = None

        self._build_layout()
        self.switch_page("dashboard")

    def _build_layout(self) -> None:
        # Left sidebar
        sidebar = tk.Frame(self, bg=COLORS["card"], width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Subtle vertical divider between sidebar and content
        tk.Frame(self, bg=COLORS["border"], width=1).pack(side="left", fill="y")

        # Sidebar header
        brand = tk.Frame(sidebar, bg=COLORS["card"], padx=SPACING["md"], pady=SPACING["lg"])
        brand.pack(fill="x")
        tk.Label(
            brand,
            text=APP_NAME,
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=FONT_TITLE,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand,
            text=APP_TAGLINE,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x")

        tk.Frame(sidebar, bg=COLORS["border"], height=1).pack(
            fill="x", padx=SPACING["md"], pady=(0, SPACING["md"])
        )

        # Navigation buttons + sliding active indicator
        self.nav_frame = tk.Frame(sidebar, bg=COLORS["card"], padx=SPACING["sm"])
        self.nav_frame.pack(fill="x")

        for key, label in self.NAV_ITEMS:
            btn = ThemedButton(
                self.nav_frame,
                text=label,
                variant="sidebar",
                anchor="w",
                padx=14,
                pady=10,
                command=lambda k=key: self.switch_page(k),
            )
            btn.pack(fill="x", pady=2)
            self.nav_buttons[key] = btn

        self.indicator = tk.Frame(self.nav_frame, bg=COLORS["accent"], width=4)

        # Bottom user info + Logout button
        bottom = tk.Frame(sidebar, bg=COLORS["card"], padx=SPACING["md"], pady=SPACING["md"])
        bottom.pack(side="bottom", fill="x")
        tk.Frame(bottom, bg=COLORS["border"], height=1).pack(
            fill="x", pady=(0, SPACING["md"])
        )
        tk.Label(
            bottom,
            text=self.user["full_name"],
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            bottom,
            text=f"@{self.user['username']}",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        ThemedButton(
            bottom,
            text="Logout",
            variant="secondary",
            command=self._handle_logout,
        ).pack(fill="x")

        # Right content area
        self.content = tk.Frame(self, bg=COLORS["bg"], padx=SPACING["lg"], pady=SPACING["lg"])
        self.content.pack(side="right", fill="both", expand=True)

        # Build pages inside the same window
        self.pages["dashboard"] = DashboardView(self.content)
        self.pages["products"] = ProductsView(self.content)
        self.pages["categories"] = CategoriesView(self.content)
        self.pages["suppliers"] = SuppliersView(self.content)
        self.pages["stock"] = StockView(self.content, user=self.user)
        self.pages["history"] = HistoryView(self.content)

    def _cancel_all_animations(self) -> None:
        self.anim.cancel_all()
        for page in self.pages.values():
            anim = getattr(page, "anim", None)
            if anim is not None:
                anim.cancel_all()

    def _handle_logout(self) -> None:
        self._cancel_all_animations()
        self.on_logout()

    def _slide_indicator_to(self, key: str) -> None:
        btn = self.nav_buttons.get(key)
        if btn is None:
            return
        self.nav_frame.update_idletasks()
        target_y = btn.winfo_y() + 4
        target_h = max(20, btn.winfo_height() - 8)
        if self._indicator_y is None:
            self._indicator_y = float(target_y)
            self.indicator.place(x=0, y=target_y, width=4, height=target_h)
            self.indicator.lift()
            return

        start_y = self._indicator_y
        if abs(target_y - start_y) < 1:
            self.indicator.place(x=0, y=target_y, width=4, height=target_h)
            return

        steps = 10
        def tick(step: int) -> None:
            t = 1.0 - (1.0 - step / steps) ** 3
            cur_y = start_y + (target_y - start_y) * t
            self._indicator_y = cur_y
            self.indicator.place(x=0, y=int(round(cur_y)), width=4, height=target_h)
            self.indicator.lift()
            if step < steps:
                self.anim.schedule(16, lambda: tick(step + 1))

        tick(1)

    def switch_page(self, key: str) -> None:
        """Highlight the active sidebar button and display the selected page."""
        if key not in self.pages:
            return

        self._cancel_all_animations()

        if self.active_key and self.active_key in self.pages:
            self.pages[self.active_key].pack_forget()
            self.nav_buttons[self.active_key].set_variant("sidebar")

        self.active_key = key
        self.nav_buttons[key].set_variant("sidebar_active")
        self._slide_indicator_to(key)
        page = self.pages[key]
        page.pack(fill="both", expand=True)

        # Refresh master-data tables when switching to them so dropdowns/counts stay current
        if hasattr(page, "refresh"):
            page.refresh()
