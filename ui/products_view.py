"""
Products management view for Stock Flow.
Supports search by name/SKU, category filtering, add, edit, and soft delete (is_active = 0).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from master_data import (
    create_product,
    delete_product,
    list_categories,
    list_products,
    list_suppliers,
    update_product,
)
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
from ui.animations import show_toast
from ui.table_helper import create_table, populate_table


class ProductDialog(tk.Toplevel):
    """Modal dialog for adding or editing a product."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        categories: list[dict],
        suppliers: list[dict],
        initial: dict | None = None,
        on_save=None,
    ):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.on_save = on_save
        initial = initial or {}
        is_edit = bool(initial)

        self.transient(parent.winfo_toplevel())
        self.grab_set()

        card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["lg"],
            pady=SPACING["lg"],
        )
        card.pack(fill="both", expand=True, padx=SPACING["md"], pady=SPACING["md"])

        tk.Label(
            card, text=title, bg=COLORS["card"], fg=COLORS["text"], font=FONT_HEADING, anchor="w"
        ).pack(fill="x", pady=(0, SPACING["md"]))

        self.sku_var = tk.StringVar(value=initial.get("sku", ""))
        self.name_var = tk.StringVar(value=initial.get("name", ""))
        self.price_var = tk.StringVar(value=str(initial.get("price", "0.00")))
        self.reorder_var = tk.StringVar(value=str(initial.get("reorder_level", "5")))

        # Map display names -> IDs for Category & Supplier dropdowns
        self.cat_map = {"None": None}
        for c in categories:
            self.cat_map[c["name"]] = c["id"]

        self.sup_map = {"None": None}
        for s in suppliers:
            self.sup_map[s["name"]] = s["id"]

        # SKU & Name
        for label_text, var in [("SKU *", self.sku_var), ("Product Name *", self.name_var)]:
            tk.Label(
                card,
                text=label_text,
                bg=COLORS["card"],
                fg=COLORS["text"],
                font=FONT_BODY_BOLD,
                anchor="w",
            ).pack(fill="x")
            entry = ttk.Entry(card, textvariable=var, font=FONT_BODY, width=42)
            entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))
            entry.bind("<Return>", lambda _e: self._submit())

        # Category Dropdown
        tk.Label(
            card, text="Category", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        default_cat = initial.get("category_name", "None")
        if default_cat not in self.cat_map:
            default_cat = "None"
        self.cat_var = tk.StringVar(value=default_cat)
        ttk.Combobox(
            card,
            textvariable=self.cat_var,
            values=list(self.cat_map.keys()),
            state="readonly",
            font=FONT_BODY,
        ).pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Supplier Dropdown
        tk.Label(
            card, text="Supplier", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        default_sup = initial.get("supplier_name", "None")
        if default_sup not in self.sup_map:
            default_sup = "None"
        self.sup_var = tk.StringVar(value=default_sup)
        ttk.Combobox(
            card,
            textvariable=self.sup_var,
            values=list(self.sup_map.keys()),
            state="readonly",
            font=FONT_BODY,
        ).pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Price & Reorder Level side-by-side
        num_row = tk.Frame(card, bg=COLORS["card"])
        num_row.pack(fill="x", pady=(0, SPACING["sm"]))

        price_col = tk.Frame(num_row, bg=COLORS["card"])
        price_col.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))
        tk.Label(
            price_col, text="Price *", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        price_entry = ttk.Entry(price_col, textvariable=self.price_var, font=FONT_BODY)
        price_entry.pack(fill="x", pady=(SPACING["xs"], 0))
        price_entry.bind("<Return>", lambda _e: self._submit())

        reorder_col = tk.Frame(num_row, bg=COLORS["card"])
        reorder_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            reorder_col,
            text="Reorder Level *",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")
        reorder_entry = ttk.Entry(reorder_col, textvariable=self.reorder_var, font=FONT_BODY)
        reorder_entry.pack(fill="x", pady=(SPACING["xs"], 0))
        reorder_entry.bind("<Return>", lambda _e: self._submit())

        qty_note = (
            f"Current quantity: {initial.get('quantity', 0)} (adjusted via Stock In/Out)."
            if is_edit
            else "Quantity starts at 0 and changes only via Stock In/Out."
        )
        tk.Label(
            card, text=qty_note, bg=COLORS["card"], fg=COLORS["muted"], font=FONT_SMALL, anchor="w"
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        self.error_var = tk.StringVar()
        tk.Label(
            card,
            textvariable=self.error_var,
            bg=COLORS["card"],
            fg=COLORS["danger"],
            font=FONT_SMALL,
            wraplength=360,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["md"]))

        btn_row = tk.Frame(card, bg=COLORS["card"])
        btn_row.pack(fill="x")
        ThemedButton(btn_row, text="Cancel", variant="secondary", command=self.destroy).pack(
            side="right", padx=(SPACING["sm"], 0)
        )
        ThemedButton(btn_row, text="Save", variant="primary", command=self._submit).pack(
            side="right"
        )

        self.bind("<Escape>", lambda _e: self.destroy())

        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        px = parent.winfo_toplevel().winfo_rootx()
        py = parent.winfo_toplevel().winfo_rooty()
        pw = parent.winfo_toplevel().winfo_width()
        ph = parent.winfo_toplevel().winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w) // 2}+{py + (ph - h) // 2}")

    def _submit(self) -> None:
        if self.on_save is None:
            return
        cat_id = self.cat_map.get(self.cat_var.get())
        sup_id = self.sup_map.get(self.sup_var.get())
        ok, msg = self.on_save(
            self.sku_var.get(),
            self.name_var.get(),
            cat_id,
            sup_id,
            self.price_var.get(),
            self.reorder_var.get(),
        )
        if not ok:
            self.error_var.set(msg)
            return
        self.destroy()


class ProductsView(tk.Frame):
    """Master-data page for products."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, bg=COLORS["bg"])
        self._products_by_id: dict[int, dict] = {}
        self._cat_filter_map: dict[str, int | None] = {"All Categories": None}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, SPACING["md"]))

        title_col = tk.Frame(header, bg=COLORS["bg"])
        title_col.pack(side="left")
        tk.Label(
            title_col, text="Products", bg=COLORS["bg"], fg=COLORS["text"], font=FONT_TITLE, anchor="w"
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Manage active SKUs, pricing, and reorder thresholds.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(anchor="w")

        actions = tk.Frame(header, bg=COLORS["bg"])
        actions.pack(side="right", pady=SPACING["xs"])
        ThemedButton(actions, text="+ Add Product", command=self._open_add).pack(
            side="left", padx=(0, SPACING["sm"])
        )
        ThemedButton(actions, text="Edit", variant="secondary", command=self._open_edit).pack(
            side="left", padx=(0, SPACING["sm"])
        )
        ThemedButton(actions, text="Delete", variant="danger", command=self._handle_delete).pack(
            side="left"
        )

        # Filter & Search bar (wraps onto a second row if space is limited)
        self.filter_bar = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["md"],
            pady=SPACING["sm"],
        )
        self.filter_bar.pack(fill="x", pady=(0, SPACING["md"]))

        g_search = tk.Frame(self.filter_bar, bg=COLORS["card"])
        tk.Label(
            g_search, text="Search:", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD
        ).pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(g_search, textvariable=self.search_var, font=FONT_BODY, width=26)
        search_entry.pack(side="left", padx=(SPACING["sm"], 0))
        search_entry.bind("<Return>", lambda _e: self._load_products())
        search_entry.bind("<KeyRelease>", lambda _e: self._load_products())
        search_entry.bind("<Escape>", lambda _e: self._reset_filters())

        g_cat = tk.Frame(self.filter_bar, bg=COLORS["card"])
        tk.Label(
            g_cat, text="Category:", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD
        ).pack(side="left")
        self.cat_filter_var = tk.StringVar(value="All Categories")
        self.cat_combo = ttk.Combobox(
            g_cat,
            textvariable=self.cat_filter_var,
            values=["All Categories"],
            state="readonly",
            font=FONT_BODY,
            width=20,
        )
        self.cat_combo.pack(side="left", padx=(SPACING["sm"], 0))
        self.cat_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_products())

        g_reset = tk.Frame(self.filter_bar, bg=COLORS["card"])
        ThemedButton(
            g_reset, text="Reset", variant="secondary", padx=16, pady=7, command=self._reset_filters
        ).pack(side="left")

        self._filter_groups = [g_search, g_cat, g_reset]
        self.filter_bar.bind("<Configure>", self._reflow_filters)

        columns = [
            ("id", "ID", 55, "center"),
            ("sku", "SKU", 100, "w"),
            ("name", "Product Name", 220, "w"),
            ("category", "Category", 130, "w"),
            ("supplier", "Supplier", 160, "w"),
            ("price", "Price", 90, "e"),
            ("quantity", "Qty", 70, "center"),
            ("reorder", "Reorder", 80, "center"),
        ]
        table_wrap, self.tree = create_table(
            self, columns, numeric_cols={"id", "price", "quantity", "reorder"}
        )
        table_wrap.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _e: self._open_edit())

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
        self.search_var.set("")
        self.cat_filter_var.set("All Categories")
        self._load_products()

    def refresh(self) -> None:
        ok, cats = list_categories()
        if ok:
            self._cat_filter_map = {"All Categories": None}
            for c in cats:
                self._cat_filter_map[c["name"]] = c["id"]
            self.cat_combo.configure(values=list(self._cat_filter_map.keys()))
            if self.cat_filter_var.get() not in self._cat_filter_map:
                self.cat_filter_var.set("All Categories")
        self._load_products()

    def _load_products(self) -> None:
        cat_id = self._cat_filter_map.get(self.cat_filter_var.get())
        ok, data = list_products(search=self.search_var.get(), category_id=cat_id)
        if not ok:
            messagebox.showerror("Database Error", data, parent=self)
            return

        self._products_by_id = {r["id"]: r for r in data}
        rows = [
            (
                r["id"],
                r["sku"],
                r["name"],
                r["category_name"],
                r["supplier_name"],
                f"{float(r['price']):.2f}",
                r["quantity"],
                r["reorder_level"],
            )
            for r in data
        ]
        populate_table(
            self.tree, rows, empty_message="No active products match your search/filter."
        )

    def _selected_product(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select Product", "Please select a product first.", parent=self)
            return None
        prod_id = int(self.tree.item(sel[0], "values")[0])
        return self._products_by_id.get(prod_id)

    def _open_add(self) -> None:
        ok_c, cats = list_categories()
        ok_s, sups = list_suppliers()
        if not ok_c or not ok_s:
            messagebox.showerror("Database Error", cats if not ok_c else sups, parent=self)
            return

        def save(sku, name, cat_id, sup_id, price_str, reorder_str):
            ok, res = create_product(sku, name, cat_id, sup_id, price_str, reorder_str)
            if ok:
                self.refresh()
                show_toast(self, f"Product '{name.strip()}' added.", kind="success")
                return True, ""
            return False, res

        ProductDialog(self, "Add Product", cats, sups, on_save=save)

    def _open_edit(self) -> None:
        product = self._selected_product()
        if not product:
            return
        ok_c, cats = list_categories()
        ok_s, sups = list_suppliers()
        if not ok_c or not ok_s:
            messagebox.showerror("Database Error", cats if not ok_c else sups, parent=self)
            return

        def save(sku, name, cat_id, sup_id, price_str, reorder_str):
            ok, msg = update_product(
                product["id"], sku, name, cat_id, sup_id, price_str, reorder_str
            )
            if ok:
                self.refresh()
                show_toast(self, f"Product '{name.strip()}' updated.", kind="success")
                return True, ""
            return False, msg

        ProductDialog(self, "Edit Product", cats, sups, initial=product, on_save=save)

    def _handle_delete(self) -> None:
        product = self._selected_product()
        if not product:
            return
        if not messagebox.askyesno(
            "Confirm Delete",
            f"Archive product '{product['name']}' (SKU: {product['sku']})?\n\n"
            "Its stock transaction history will be preserved.",
            parent=self,
        ):
            return
        ok, msg = delete_product(product["id"])
        if not ok:
            messagebox.showerror("Database Error", msg, parent=self)
            return
        self.refresh()
        show_toast(self, f"Product '{product['name']}' archived.", kind="info")
