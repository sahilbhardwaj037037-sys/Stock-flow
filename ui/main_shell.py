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
from ui.categories_view import CategoriesView
from ui.placeholder_views import PlaceholderPage
from ui.products_view import ProductsView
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

        self._build_layout()
        self.switch_page("products")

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

        # Navigation buttons
        nav_frame = tk.Frame(sidebar, bg=COLORS["card"], padx=SPACING["sm"])
        nav_frame.pack(fill="x")

        for key, label in self.NAV_ITEMS:
            btn = ThemedButton(
                nav_frame,
                text=label,
                variant="sidebar",
                anchor="w",
                padx=14,
                pady=10,
                command=lambda k=key: self.switch_page(k),
            )
            btn.pack(fill="x", pady=2)
            self.nav_buttons[key] = btn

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
            command=self.on_logout,
        ).pack(fill="x")

        # Right content area
        self.content = tk.Frame(self, bg=COLORS["bg"], padx=SPACING["lg"], pady=SPACING["lg"])
        self.content.pack(side="right", fill="both", expand=True)

        # Build pages inside the same window
        self.pages["dashboard"] = PlaceholderPage(
            self.content,
            "Dashboard",
            "Overview of stock value, low-stock alerts, and recent activity.",
            "Dashboard KPIs & alerts will be added in Step 5.",
        )
        self.pages["products"] = ProductsView(self.content)
        self.pages["categories"] = CategoriesView(self.content)
        self.pages["suppliers"] = SuppliersView(self.content)
        self.pages["stock"] = PlaceholderPage(
            self.content,
            "Stock In/Out",
            "Record incoming shipments and outgoing stock adjustments.",
            "Stock In/Out transactions will be added in Step 4.",
        )
        self.pages["history"] = PlaceholderPage(
            self.content,
            "History",
            "Full audit log of all stock movements.",
            "Transaction history & CSV export will be added in Step 4/5.",
        )

    def switch_page(self, key: str) -> None:
        """Highlight the active sidebar button and display the selected page."""
        if key not in self.pages:
            return

        if self.active_key and self.active_key in self.pages:
            self.pages[self.active_key].pack_forget()
            self.nav_buttons[self.active_key].set_variant("sidebar")

        self.active_key = key
        self.nav_buttons[key].set_variant("sidebar_active")
        page = self.pages[key]
        page.pack(fill="both", expand=True)

        # Refresh master-data tables when switching to them so dropdowns/counts stay current
        if hasattr(page, "refresh"):
            page.refresh()
