"""
Scrollable Dashboard view for Stock Flow.
Displays 4 KPI cards, low-stock alerts with color+text status,
stock-by-category bar chart on tk.Canvas, and recent 10 transactions.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from inventory_service import get_dashboard_summary, get_stock_status
from theme import (
    COLORS,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_HEADING,
    FONT_SMALL,
    FONT_TITLE,
    SPACING,
    ThemedButton,
)
from ui.animations import AnimationTracker, animate_progress, count_up_var
from ui.scroll_helper import enable_scrolling
from ui.table_helper import create_table, populate_table


class DashboardView(tk.Frame):
    """Scrollable analytics and alerts dashboard."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, bg=COLORS["bg"])
        self._category_data: list[dict] = []
        self._chart_progress = 1.0
        self.anim = AnimationTracker(self)
        self._build_scrollable_shell()
        self._build_content()
        self.refresh()

    def _build_scrollable_shell(self) -> None:
        self.canvas = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=COLORS["bg"])
        self._window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._window_id, width=e.width),
        )
        enable_scrolling(self.canvas, vertical=True, horizontal=False)

    def _build_content(self) -> None:
        # Header
        header = tk.Frame(self.inner, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, SPACING["md"]))

        title_col = tk.Frame(header, bg=COLORS["bg"])
        title_col.pack(side="left")
        tk.Label(
            title_col, text="Dashboard", bg=COLORS["bg"], fg=COLORS["text"], font=FONT_TITLE, anchor="w"
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Live overview of active inventory, alerts, and recent activity.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(anchor="w")

        ThemedButton(
            header, text="Refresh", variant="secondary", padx=14, pady=8, command=self.refresh
        ).pack(side="right", pady=SPACING["xs"])

        # 4 KPI Cards
        kpi_row = tk.Frame(self.inner, bg=COLORS["bg"])
        kpi_row.pack(fill="x", pady=(0, SPACING["lg"]))

        self.kpi_vars = {
            "total_products": tk.StringVar(value="0"),
            "total_units": tk.StringVar(value="0"),
            "total_value": tk.StringVar(value="0.00"),
            "low_stock_count": tk.StringVar(value="0"),
        }

        cards_meta = [
            ("total_products", "Active Products", COLORS["primary"]),
            ("total_units", "Total Units", COLORS["text"]),
            ("total_value", "Total Stock Value", COLORS["success"]),
            ("low_stock_count", "Low-Stock Items", COLORS["warning"]),
        ]
        for idx, (key, label, val_color) in enumerate(cards_meta):
            card = tk.Frame(
                kpi_row,
                bg=COLORS["card"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
                padx=SPACING["md"],
                pady=SPACING["md"],
            )
            card.grid(
                row=0,
                column=idx,
                sticky="nsew",
                padx=(0 if idx == 0 else SPACING["sm"], 0),
            )
            kpi_row.grid_columnconfigure(idx, weight=1)

            tk.Label(
                card, text=label, bg=COLORS["card"], fg=COLORS["muted"], font=FONT_SMALL, anchor="w"
            ).pack(fill="x")
            tk.Label(
                card,
                textvariable=self.kpi_vars[key],
                bg=COLORS["card"],
                fg=val_color,
                font=(FONT_TITLE[0], 22, "bold"),
                anchor="w",
            ).pack(fill="x", pady=(SPACING["xs"], 0))

        # Middle row: Low-Stock List + Category Bar Chart
        mid_row = tk.Frame(self.inner, bg=COLORS["bg"])
        mid_row.pack(fill="x", pady=(0, SPACING["lg"]))
        mid_row.grid_columnconfigure(0, weight=1)
        mid_row.grid_columnconfigure(1, weight=1)

        # Low-stock card
        low_card = tk.Frame(
            mid_row,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["md"],
            pady=SPACING["md"],
        )
        low_card.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["sm"]))

        tk.Label(
            low_card,
            text="Low-Stock Alerts",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        low_cols = [
            ("sku", "SKU", 80, "w"),
            ("name", "Product", 150, "w"),
            ("qty", "Qty", 55, "center"),
            ("reorder", "Min", 55, "center"),
            ("status", "Status", 95, "center"),
        ]
        low_wrap, self.low_tree = create_table(low_card, low_cols, numeric_cols={"qty", "reorder"})
        self.low_tree.configure(height=6)
        self.low_tree.tag_configure("status_out", background="#FEF2F2", foreground=COLORS["danger"])
        self.low_tree.tag_configure("status_low", background="#FFFBEB", foreground=COLORS["warning"])
        self.low_tree.tag_configure("status_ok", background="#F0FDF4", foreground=COLORS["success"])
        low_wrap.pack(fill="both", expand=True)

        # Bar chart card
        chart_card = tk.Frame(
            mid_row,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["md"],
            pady=SPACING["md"],
        )
        chart_card.grid(row=0, column=1, sticky="nsew", padx=(SPACING["sm"], 0))

        tk.Label(
            chart_card,
            text="Stock Units by Category",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        self.chart_canvas = tk.Canvas(
            chart_card, bg=COLORS["card"], height=210, highlightthickness=0
        )
        self.chart_canvas.pack(fill="both", expand=True)
        self.chart_canvas.bind("<Configure>", lambda _e: self._draw_chart(self._chart_progress))

        # Recent 10 transactions card
        tx_card = tk.Frame(
            self.inner,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["md"],
            pady=SPACING["md"],
        )
        tx_card.pack(fill="x", pady=(0, SPACING["md"]))

        tk.Label(
            tx_card,
            text="Recent 10 Transactions",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        tx_cols = [
            ("created_at", "Date & Time", 155, "w"),
            ("sku", "SKU", 90, "w"),
            ("product", "Product", 200, "w"),
            ("type", "Type", 65, "center"),
            ("qty", "Qty", 65, "center"),
            ("user", "User", 130, "w"),
        ]
        tx_wrap, self.tx_tree = create_table(tx_card, tx_cols, numeric_cols={"qty"})
        self.tx_tree.configure(height=7)
        tx_wrap.pack(fill="both", expand=True)

    def refresh(self) -> None:
        self.anim.cancel_all()
        ok, data = get_dashboard_summary()
        if not ok:
            messagebox.showerror("Database Error", data, parent=self)
            return

        kpis = data["kpis"]
        count_up_var(self.anim, self.kpi_vars["total_products"], float(kpis["total_products"]))
        count_up_var(self.anim, self.kpi_vars["total_units"], float(kpis["total_units"]))
        count_up_var(
            self.anim, self.kpi_vars["total_value"], float(kpis["total_value"]), is_currency=True
        )
        count_up_var(self.anim, self.kpi_vars["low_stock_count"], float(kpis["low_stock_count"]))

        # Populate low-stock items with color + text status
        for item in self.low_tree.get_children():
            self.low_tree.delete(item)
        low_empty_lbl = getattr(self.low_tree, "_empty_label", None)
        if not data["low_stock_items"]:
            if low_empty_lbl is not None:
                low_empty_lbl.configure(text="All active products are sufficiently stocked.")
                low_empty_lbl.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if low_empty_lbl is not None:
                low_empty_lbl.place_forget()
            for row in data["low_stock_items"]:
                qty = int(row["quantity"])
                reorder = int(row["reorder_level"])
                status_text, _ = get_stock_status(qty, reorder)
                tag = "status_out" if qty <= 0 else "status_low"
                self.low_tree.insert(
                    "",
                    "end",
                    values=(row["sku"], row["name"], qty, reorder, status_text),
                    tags=(tag,),
                )

        # Populate recent 10 transactions
        tx_rows = []
        for r in data["recent_transactions"]:
            prod_name = r["product_name"]
            if r["product_active"] == 0:
                prod_name += " (Archived)"
            tx_rows.append(
                (str(r["created_at"]), r["sku"], prod_name, r["type"], r["quantity"], r["user_name"])
            )
        populate_table(self.tx_tree, tx_rows, empty_message="No stock transactions recorded yet.")

        self._category_data = data["category_stock"]
        animate_progress(
            self.anim,
            lambda p: self._draw_chart(progress=p),
            duration_ms=300,
            steps=14,
        )

    def _draw_chart(self, progress: float = 1.0) -> None:
        """Draw a clean horizontal bar chart of stock units by category on tk.Canvas."""
        self._chart_progress = progress
        c = self.chart_canvas
        c.delete("all")
        width = c.winfo_width()
        height = c.winfo_height()
        if width < 60 or height < 60:
            return

        if not self._category_data:
            c.create_text(
                width // 2,
                height // 2,
                text="No category data available",
                fill=COLORS["muted"],
                font=FONT_BODY,
            )
            return

        max_units = max(int(item["total_units"]) for item in self._category_data) or 1
        top_pad = 12
        bottom_pad = 12
        left_label_w = 130
        right_val_w = 50
        bar_area_w = max(40, width - left_label_w - right_val_w - 16)

        count = len(self._category_data)
        row_h = min(38, max(24, (height - top_pad - bottom_pad) // max(1, count)))

        for i, item in enumerate(self._category_data):
            y_center = top_pad + i * row_h + row_h // 2
            if y_center + 10 > height:
                break
            units = int(item["total_units"])
            name = item["category_name"]
            if len(name) > 16:
                name = name[:15] + "…"

            c.create_text(
                8,
                y_center,
                text=name,
                anchor="w",
                fill=COLORS["text"],
                font=FONT_SMALL,
            )

            # Background track
            bar_x0 = left_label_w
            bar_h = max(12, row_h - 14)
            bar_y0 = y_center - bar_h // 2
            bar_y1 = y_center + bar_h // 2
            c.create_rectangle(
                bar_x0,
                bar_y0,
                bar_x0 + bar_area_w,
                bar_y1,
                fill=COLORS["bg"],
                outline="",
            )

            # Filled bar (animated with progress 0.0 -> 1.0)
            fill_w = int((units / max_units) * bar_area_w * progress) if units > 0 else 0
            if fill_w > 0:
                bar_color = COLORS["primary"] if i % 2 == 0 else COLORS["accent"]
                c.create_rectangle(
                    bar_x0,
                    bar_y0,
                    bar_x0 + fill_w,
                    bar_y1,
                    fill=bar_color,
                    outline="",
                )

            c.create_text(
                bar_x0 + bar_area_w + 8,
                y_center,
                text=str(units),
                anchor="w",
                fill=COLORS["text"],
                font=FONT_BODY_BOLD,
            )
