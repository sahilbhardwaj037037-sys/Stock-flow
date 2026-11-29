"""
Categories management view for Stock Flow.
Supports listing, sorting, adding, editing, and safe deletion (blocked if in use).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from master_data import (
    create_category,
    delete_category,
    list_categories,
    update_category,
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


class CategoryDialog(tk.Toplevel):
    """Modal dialog for adding or editing a category."""

    def __init__(self, parent: tk.Misc, title: str, initial_name: str = "", on_save=None):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.on_save = on_save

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

        tk.Label(
            card,
            text="Category Name *",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")

        self.name_var = tk.StringVar(value=initial_name)
        self.name_entry = ttk.Entry(card, textvariable=self.name_var, font=FONT_BODY, width=36)
        self.name_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        self.error_var = tk.StringVar()
        tk.Label(
            card,
            textvariable=self.error_var,
            bg=COLORS["card"],
            fg=COLORS["danger"],
            font=FONT_SMALL,
            wraplength=320,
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

        self.name_entry.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())

        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        px = parent.winfo_toplevel().winfo_rootx()
        py = parent.winfo_toplevel().winfo_rooty()
        pw = parent.winfo_toplevel().winfo_width()
        ph = parent.winfo_toplevel().winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w) // 2}+{py + (ph - h) // 2}")
        self.name_entry.focus_set()

    def _submit(self) -> None:
        if self.on_save is None:
            return
        ok, msg = self.on_save(self.name_var.get())
        if not ok:
            self.error_var.set(msg)
            return
        self.destroy()


class CategoriesView(tk.Frame):
    """Master-data page for product categories."""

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
            title_col, text="Categories", bg=COLORS["bg"], fg=COLORS["text"], font=FONT_TITLE, anchor="w"
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Organize your inventory into clear product groups.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_BODY,
            anchor="w",
        ).pack(anchor="w")

        actions = tk.Frame(header, bg=COLORS["bg"])
        actions.pack(side="right", pady=SPACING["xs"])
        ThemedButton(actions, text="+ Add Category", command=self._open_add).pack(
            side="left", padx=(0, SPACING["sm"])
        )
        ThemedButton(actions, text="Edit", variant="secondary", command=self._open_edit).pack(
            side="left", padx=(0, SPACING["sm"])
        )
        ThemedButton(actions, text="Delete", variant="danger", command=self._handle_delete).pack(
            side="left"
        )

        columns = [
            ("id", "ID", 70, "center"),
            ("name", "Category Name", 360, "w"),
            ("product_count", "Active Products", 140, "center"),
        ]
        table_wrap, self.tree = create_table(self, columns, numeric_cols={"id", "product_count"})
        table_wrap.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _e: self._open_edit())

    def refresh(self) -> None:
        ok, data = list_categories()
        if not ok:
            messagebox.showerror("Database Error", data, parent=self)
            return
        rows = [(r["id"], r["name"], r["product_count"]) for r in data]
        populate_table(self.tree, rows, empty_message="No categories yet. Click '+ Add Category' to create one.")

    def _selected_row(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select Category", "Please select a category first.", parent=self)
            return None
        return self.tree.item(sel[0], "values")

    def _open_add(self) -> None:
        def save(name: str):
            ok, res = create_category(name)
            if ok:
                self.refresh()
                show_toast(self, f"Category '{name.strip()}' added.", kind="success")
                return True, ""
            return False, res

        CategoryDialog(self, "Add Category", on_save=save)

    def _open_edit(self) -> None:
        vals = self._selected_row()
        if not vals:
            return
        cat_id, current_name = int(vals[0]), vals[1]

        def save(name: str):
            ok, msg = update_category(cat_id, name)
            if ok:
                self.refresh()
                show_toast(self, f"Category '{name.strip()}' updated.", kind="success")
                return True, ""
            return False, msg

        CategoryDialog(self, "Edit Category", initial_name=current_name, on_save=save)

    def _handle_delete(self) -> None:
        vals = self._selected_row()
        if not vals:
            return
        cat_id, name = int(vals[0]), vals[1]
        if not messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete category '{name}'?",
            parent=self,
        ):
            return
        ok, msg = delete_category(cat_id)
        if not ok:
            messagebox.showwarning("Cannot Delete Category", msg, parent=self)
            return
        self.refresh()
        show_toast(self, f"Category '{name}' deleted.", kind="info")
