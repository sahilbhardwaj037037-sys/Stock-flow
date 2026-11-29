"""
Suppliers management view for Stock Flow.
Supports listing, sorting, adding, editing, and safe deletion (blocked if in use).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from master_data import (
    create_supplier,
    delete_supplier,
    list_suppliers,
    update_supplier,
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


class SupplierDialog(tk.Toplevel):
    """Modal dialog for adding or editing a supplier."""

    def __init__(self, parent: tk.Misc, title: str, initial: dict | None = None, on_save=None):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.on_save = on_save
        initial = initial or {}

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

        self.name_var = tk.StringVar(value=initial.get("name", ""))
        self.phone_var = tk.StringVar(value=initial.get("phone", ""))
        self.email_var = tk.StringVar(value=initial.get("email", ""))
        self.address_var = tk.StringVar(value=initial.get("address", ""))

        fields = [
            ("Supplier Name *", self.name_var),
            ("Phone", self.phone_var),
            ("Email", self.email_var),
            ("Address", self.address_var),
        ]
        entries = []
        for label_text, var in fields:
            tk.Label(
                card,
                text=label_text,
                bg=COLORS["card"],
                fg=COLORS["text"],
                font=FONT_BODY_BOLD,
                anchor="w",
            ).pack(fill="x")
            entry = ttk.Entry(card, textvariable=var, font=FONT_BODY, width=40)
            entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))
            entry.bind("<Return>", lambda _e: self._submit())
            entries.append(entry)

        self.error_var = tk.StringVar()
        tk.Label(
            card,
            textvariable=self.error_var,
            bg=COLORS["card"],
            fg=COLORS["danger"],
            font=FONT_SMALL,
            wraplength=340,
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
        entries[0].focus_set()

    def _submit(self) -> None:
        if self.on_save is None:
            return
        ok, msg = self.on_save(
            self.name_var.get(),
            self.phone_var.get(),
            self.email_var.get(),
            self.address_var.get(),
        )
        if not ok:
            self.error_var.set(msg)
            return
        self.destroy()


class SuppliersView(tk.Frame):
    """Master-data page for suppliers."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, bg=COLORS["bg"])
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, SPACING["md"]))

        title_col = tk.Frame(header, bg=COLORS["bg"])
        title_col.pack(side="left")
        tk.Label(
            title_col, text="Suppliers", bg=COLORS["bg"], fg=COLORS["text"], font=FONT_TITLE, anchor="w"
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Manage vendor contacts and product supply sources.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(anchor="w")

        actions = tk.Frame(header, bg=COLORS["bg"])
        actions.pack(side="right", pady=SPACING["xs"])
        ThemedButton(actions, text="+ Add Supplier", command=self._open_add).pack(
            side="left", padx=(0, SPACING["sm"])
        )
        ThemedButton(actions, text="Edit", variant="secondary", command=self._open_edit).pack(
            side="left", padx=(0, SPACING["sm"])
        )
        ThemedButton(actions, text="Delete", variant="danger", command=self._handle_delete).pack(
            side="left"
        )

        columns = [
            ("id", "ID", 60, "center"),
            ("name", "Supplier Name", 200, "w"),
            ("phone", "Phone", 120, "w"),
            ("email", "Email", 190, "w"),
            ("address", "Address", 220, "w"),
            ("product_count", "Products", 90, "center"),
        ]
        table_wrap, self.tree = create_table(self, columns, numeric_cols={"id", "product_count"})
        table_wrap.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _e: self._open_edit())

    def refresh(self) -> None:
        ok, data = list_suppliers()
        if not ok:
            messagebox.showerror("Database Error", data, parent=self)
            return
        rows = [
            (r["id"], r["name"], r["phone"], r["email"], r["address"], r["product_count"])
            for r in data
        ]
        populate_table(self.tree, rows, empty_message="No suppliers yet. Click '+ Add Supplier' to create one.")

    def _selected_row(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select Supplier", "Please select a supplier first.", parent=self)
            return None
        return self.tree.item(sel[0], "values")

    def _open_add(self) -> None:
        def save(name, phone, email, address):
            ok, res = create_supplier(name, phone, email, address)
            if ok:
                self.refresh()
                show_toast(self, f"Supplier '{name.strip()}' added.", kind="success")
                return True, ""
            return False, res

        SupplierDialog(self, "Add Supplier", on_save=save)

    def _open_edit(self) -> None:
        vals = self._selected_row()
        if not vals:
            return
        sup_id = int(vals[0])
        initial = {
            "name": vals[1],
            "phone": vals[2],
            "email": vals[3],
            "address": vals[4],
        }

        def save(name, phone, email, address):
            ok, msg = update_supplier(sup_id, name, phone, email, address)
            if ok:
                self.refresh()
                show_toast(self, f"Supplier '{name.strip()}' updated.", kind="success")
                return True, ""
            return False, msg

        SupplierDialog(self, "Edit Supplier", initial=initial, on_save=save)

    def _handle_delete(self) -> None:
        vals = self._selected_row()
        if not vals:
            return
        sup_id, name = int(vals[0]), vals[1]
        if not messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete supplier '{name}'?",
            parent=self,
        ):
            return
        ok, msg = delete_supplier(sup_id)
        if not ok:
            messagebox.showwarning("Cannot Delete Supplier", msg, parent=self)
            return
        self.refresh()
        show_toast(self, f"Supplier '{name}' deleted.", kind="info")
