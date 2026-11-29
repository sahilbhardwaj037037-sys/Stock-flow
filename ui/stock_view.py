"""
Stock In/Out view for Stock Flow.
Allows recording incoming and outgoing stock movements for active products
with live current-stock display and color-coded status labels.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from inventory_service import get_stock_status, record_stock_movement
from master_data import list_products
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


class StockView(tk.Frame):
    """Page for recording Stock IN and Stock OUT transactions."""

    def __init__(self, master: tk.Misc, user: dict):
        super().__init__(master, bg=COLORS["bg"])
        self.user = user
        self._products_by_label: dict[str, dict] = {}
        self.move_type = "IN"
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        tk.Label(
            self, text="Stock In / Out", bg=COLORS["bg"], fg=COLORS["text"], font=FONT_TITLE, anchor="w"
        ).pack(fill="x", pady=(0, SPACING["xs"]))
        tk.Label(
            self,
            text="Record incoming stock or outgoing sales/usage. Changes are atomic and logged.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["md"]))

        card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=SPACING["lg"],
            pady=SPACING["lg"],
        )
        card.pack(fill="x")

        # Product selector
        tk.Label(
            card, text="Product *", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        self.product_var = tk.StringVar()
        self.product_combo = ttk.Combobox(
            card, textvariable=self.product_var, state="readonly", font=FONT_BODY
        )
        self.product_combo.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))
        self.product_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_stock_preview())

        # Live stock status banner
        status_row = tk.Frame(card, bg=COLORS["bg"], padx=SPACING["md"], pady=SPACING["sm"])
        status_row.pack(fill="x", pady=(0, SPACING["md"]))

        self.stock_info_var = tk.StringVar(value="Current Stock: —")
        tk.Label(
            status_row,
            textvariable=self.stock_info_var,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
        ).pack(side="left")

        self.status_badge = tk.Label(
            status_row,
            text="",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY_BOLD,
            padx=8,
        )
        self.status_badge.pack(side="right")

        # Transaction Type toggle buttons (IN / OUT)
        tk.Label(
            card,
            text="Movement Type *",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")

        type_row = tk.Frame(card, bg=COLORS["card"])
        type_row.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        self.in_btn = ThemedButton(
            type_row,
            text="Stock IN (+)",
            variant="primary",
            command=lambda: self._set_type("IN"),
        )
        self.in_btn.pack(side="left", padx=(0, SPACING["sm"]))

        self.out_btn = ThemedButton(
            type_row,
            text="Stock OUT (-)",
            variant="secondary",
            command=lambda: self._set_type("OUT"),
        )
        self.out_btn.pack(side="left")

        # Quantity
        tk.Label(
            card,
            text="Quantity (whole number > 0) *",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")
        self.qty_var = tk.StringVar()
        qty_entry = ttk.Entry(card, textvariable=self.qty_var, font=FONT_BODY)
        qty_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))
        qty_entry.bind("<Return>", lambda _e: self._handle_submit())
        qty_entry.bind("<Escape>", lambda _e: self._clear_inputs())

        # Note
        tk.Label(
            card, text="Note (optional)", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        self.note_var = tk.StringVar()
        note_entry = ttk.Entry(card, textvariable=self.note_var, font=FONT_BODY)
        note_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))
        note_entry.bind("<Return>", lambda _e: self._handle_submit())
        note_entry.bind("<Escape>", lambda _e: self._clear_inputs())

        # Feedback message
        self.feedback_var = tk.StringVar()
        self.feedback_label = tk.Label(
            card,
            textvariable=self.feedback_var,
            bg=COLORS["card"],
            fg=COLORS["danger"],
            font=FONT_SMALL,
            wraplength=560,
            justify="left",
            anchor="w",
        )
        self.feedback_label.pack(fill="x", pady=(0, SPACING["sm"]))

        ThemedButton(
            card,
            text="Submit Transaction",
            variant="primary",
            command=self._handle_submit,
        ).pack(anchor="w")

    def _clear_inputs(self) -> None:
        self.qty_var.set("")
        self.note_var.set("")
        self.feedback_var.set("")

    def _set_type(self, move_type: str) -> None:
        self.move_type = move_type
        if move_type == "IN":
            self.in_btn.set_variant("primary")
            self.out_btn.set_variant("secondary")
        else:
            self.in_btn.set_variant("secondary")
            self.out_btn.set_variant("danger")

    def refresh(self) -> None:
        current_label = self.product_var.get()
        ok, data = list_products()
        if not ok:
            messagebox.showerror("Database Error", data, parent=self)
            return

        self._products_by_label = {
            f"{p['sku']} — {p['name']}": p for p in data
        }
        labels = list(self._products_by_label.keys())
        self.product_combo.configure(values=labels)

        if current_label in self._products_by_label:
            self.product_var.set(current_label)
        elif labels:
            self.product_var.set(labels[0])
        else:
            self.product_var.set("")

        self._update_stock_preview()

    def _update_stock_preview(self) -> None:
        product = self._products_by_label.get(self.product_var.get())
        if not product:
            self.stock_info_var.set("Current Stock: No active products")
            self.status_badge.configure(text="")
            return

        qty = int(product["quantity"])
        reorder = int(product["reorder_level"])
        status_text, status_color = get_stock_status(qty, reorder)
        self.stock_info_var.set(
            f"Current Stock: {qty} unit(s)   (Reorder level: {reorder})"
        )
        self.status_badge.configure(text=status_text, fg=status_color)

    def _handle_submit(self) -> None:
        self.feedback_var.set("")
        product = self._products_by_label.get(self.product_var.get())
        product_id = product["id"] if product else None

        ok, result = record_stock_movement(
            product_id=product_id,
            user_id=self.user.get("id"),
            move_type=self.move_type,
            qty_str=self.qty_var.get(),
            note=self.note_var.get(),
        )
        if not ok:
            self.feedback_label.configure(fg=COLORS["danger"])
            self.feedback_var.set(result)
            show_toast(self, result, kind="error")
            return

        self.qty_var.set("")
        self.note_var.set("")
        msg = f"Updated '{result['product_name']}' — new stock: {result['new_quantity']} unit(s)."
        self.feedback_label.configure(fg=COLORS["success"])
        self.feedback_var.set(msg)
        show_toast(self, msg, kind="success")
        self.refresh()
