"""
Transaction history view for Stock Flow.
Displays all stock movements (including archived products), supports filtering
by product, type, and date (YYYY-MM-DD), and exports filtered rows to CSV.
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from inventory_service import (
    export_transactions_csv,
    list_all_products_for_history,
    list_transactions,
)
from theme import (
    COLORS,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_TITLE,
    SPACING,
    ThemedButton,
)
from ui.animations import show_toast
from ui.table_helper import create_table, populate_table


class HistoryView(tk.Frame):
    """Audit log of all stock IN/OUT transactions."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, bg=COLORS["bg"])
        self._product_map: dict[str, int | None] = {"All Products": None}
        self._current_rows: list[dict] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, SPACING["md"]))

        title_col = tk.Frame(header, bg=COLORS["bg"])
        title_col.pack(side="left")
        tk.Label(
            title_col, text="Transaction History", bg=COLORS["bg"], fg=COLORS["text"], font=FONT_TITLE, anchor="w"
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Complete audit trail of stock movements, including archived products.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(anchor="w")

        ThemedButton(
            header,
            text="Export CSV",
            variant="primary",
            command=self._handle_export,
        ).pack(side="right", pady=SPACING["xs"])

        # Filter bar (wraps controls onto a second row if space is limited)
        self.filter_bar = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["md"],
            pady=SPACING["sm"],
        )
        self.filter_bar.pack(fill="x", pady=(0, SPACING["md"]))

        g_prod = tk.Frame(self.filter_bar, bg=COLORS["card"])
        tk.Label(
            g_prod, text="Product:", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD
        ).pack(side="left")
        self.product_var = tk.StringVar(value="All Products")
        self.product_combo = ttk.Combobox(
            g_prod,
            textvariable=self.product_var,
            values=["All Products"],
            state="readonly",
            font=FONT_BODY,
            width=22,
        )
        self.product_combo.pack(side="left", padx=(SPACING["xs"], 0))
        self.product_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_transactions())

        g_type = tk.Frame(self.filter_bar, bg=COLORS["card"])
        tk.Label(
            g_type, text="Type:", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD
        ).pack(side="left")
        self.type_var = tk.StringVar(value="ALL")
        type_combo = ttk.Combobox(
            g_type,
            textvariable=self.type_var,
            values=["ALL", "IN", "OUT"],
            state="readonly",
            font=FONT_BODY,
            width=7,
        )
        type_combo.pack(side="left", padx=(SPACING["xs"], 0))
        type_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_transactions())

        g_date = tk.Frame(self.filter_bar, bg=COLORS["card"])
        tk.Label(
            g_date,
            text="Date (YYYY-MM-DD):",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
        ).pack(side="left")
        self.date_var = tk.StringVar()
        date_entry = ttk.Entry(g_date, textvariable=self.date_var, font=FONT_BODY, width=12)
        date_entry.pack(side="left", padx=(SPACING["xs"], 0))
        date_entry.bind("<Return>", lambda _e: self._load_transactions())
        date_entry.bind("<Escape>", lambda _e: self._reset_filters())

        g_btns = tk.Frame(self.filter_bar, bg=COLORS["card"])
        ThemedButton(
            g_btns, text="Filter", variant="primary", padx=16, pady=7, command=self._load_transactions
        ).pack(side="left", padx=(0, SPACING["xs"]))
        ThemedButton(
            g_btns, text="Reset", variant="secondary", padx=16, pady=7, command=self._reset_filters
        ).pack(side="left")

        self._filter_groups = [g_prod, g_type, g_date, g_btns]
        self.filter_bar.bind("<Configure>", self._reflow_filters)

        columns = [
            ("id", "ID", 55, "center"),
            ("created_at", "Date & Time", 155, "w"),
            ("sku", "SKU", 95, "w"),
            ("product", "Product", 200, "w"),
            ("type", "Type", 70, "center"),
            ("quantity", "Qty", 70, "center"),
            ("user", "User", 130, "w"),
            ("note", "Note", 200, "w"),
        ]
        table_wrap, self.tree = create_table(self, columns, numeric_cols={"id", "quantity"})
        table_wrap.pack(fill="both", expand=True)

    def _reflow_filters(self, event=None) -> None:
        """Wrap filter groups onto additional rows when horizontal space is limited."""
        avail_w = (event.width if event else self.filter_bar.winfo_width()) - (SPACING["md"] * 2)
        if avail_w <= 1:
            return
        row, col, used_w = 0, 0, 0
        gap = SPACING["md"]
        for grp in self._filter_groups:
            gw = grp.winfo_reqwidth()
            if col > 0 and used_w + gap + gw > avail_w:
                row += 1
                col = 0
                used_w = 0
            grp.grid(
                row=row,
                column=col,
                sticky="w",
                padx=(0, gap),
                pady=(0 if row == 0 else SPACING["xs"], 0),
            )
            used_w += (gap if col > 0 else 0) + gw
            col += 1

    def _reset_filters(self) -> None:
        self.product_var.set("All Products")
        self.type_var.set("ALL")
        self.date_var.set("")
        self._load_transactions()

    def refresh(self) -> None:
        ok, products = list_all_products_for_history()
        if ok:
            self._product_map = {"All Products": None}
            for p in products:
                label = f"{p['sku']} — {p['name']}"
                if p["is_active"] == 0:
                    label += " (Archived)"
                self._product_map[label] = p["id"]
            self.product_combo.configure(values=list(self._product_map.keys()))
            if self.product_var.get() not in self._product_map:
                self.product_var.set("All Products")
        self._load_transactions()

    def _load_transactions(self) -> None:
        prod_id = self._product_map.get(self.product_var.get())
        ok, data = list_transactions(
            product_id=prod_id,
            move_type=self.type_var.get(),
            date_str=self.date_var.get(),
        )
        if not ok:
            messagebox.showwarning("Filter Error", data, parent=self)
            return

        self._current_rows = data
        rows = []
        for r in data:
            prod_name = r["product_name"]
            if r["product_active"] == 0:
                prod_name += " (Archived)"
            rows.append(
                (
                    r["id"],
                    str(r["created_at"]),
                    r["sku"],
                    prod_name,
                    r["type"],
                    r["quantity"],
                    r["user_name"],
                    r["note"],
                )
            )
        populate_table(
            self.tree, rows, empty_message="No transactions match the selected filters."
        )

    def _handle_export(self) -> None:
        if not self._current_rows:
            messagebox.showinfo("Nothing to Export", "There are no filtered rows to export.", parent=self)
            return
        filepath = filedialog.asksaveasfilename(
            parent=self,
            title="Export Filtered Transactions",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile="stock_history.csv",
        )
        if not filepath:
            return
        ok, msg = export_transactions_csv(filepath, self._current_rows)
        if not ok:
            messagebox.showerror("Export Failed", msg, parent=self)
            return
        show_toast(self, msg, kind="success")
