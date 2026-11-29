"""
Reusable Treeview table helper with scrollbars, alternating row colors,
and click-to-sort column headers.
"""

import tkinter as tk
from tkinter import ttk

from theme import COLORS
from ui.scroll_helper import enable_scrolling


def create_table(
    parent: tk.Misc,
    columns: list[tuple[str, str, int, str]],
    numeric_cols: set[str] | None = None,
) -> tuple[tk.Frame, ttk.Treeview]:
    """
    Create a styled ttk.Treeview with vertical & horizontal scrollbars.
    columns: list of (col_id, heading_text, width, anchor)
    """
    numeric_cols = numeric_cols or set()

    wrapper = tk.Frame(
        parent,
        bg=COLORS["card"],
        highlightbackground=COLORS["border"],
        highlightthickness=1,
    )

    col_ids = [c[0] for c in columns]
    tree = ttk.Treeview(wrapper, columns=col_ids, show="headings", selectmode="browse")

    y_scroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
    x_scroll = ttk.Scrollbar(wrapper, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

    tree.grid(row=0, column=0, sticky="nsew")
    y_scroll.grid(row=0, column=1, sticky="ns")
    x_scroll.grid(row=1, column=0, sticky="ew")

    wrapper.grid_rowconfigure(0, weight=1)
    wrapper.grid_columnconfigure(0, weight=1)

    # Alternate row colors (explicit foreground for macOS Dark Mode safety)
    tree.tag_configure("even", background="#FFFFFF", foreground=COLORS["text"])
    tree.tag_configure("odd", background="#F8FAFC", foreground=COLORS["text"])

    sort_state = {"col": None, "reverse": False}

    def sort_by(col_id: str) -> None:
        reverse = (
            not sort_state["reverse"] if sort_state["col"] == col_id else False
        )
        sort_state["col"] = col_id
        sort_state["reverse"] = reverse

        items = [(tree.set(iid, col_id), iid) for iid in tree.get_children("")]

        def sort_key(pair):
            val = pair[0]
            if col_id in numeric_cols:
                try:
                    return float(str(val).replace(",", ""))
                except ValueError:
                    return 0.0
            return str(val).lower()

        items.sort(key=sort_key, reverse=reverse)
        for index, (_, iid) in enumerate(items):
            tree.move(iid, "", index)
            tree.item(iid, tags=("even" if index % 2 == 0 else "odd",))

    for col_id, heading, width, anchor in columns:
        tree.heading(col_id, text=heading, command=lambda c=col_id: sort_by(c))
        tree.column(col_id, width=width, minwidth=60, anchor=anchor)

    enable_scrolling(tree, vertical=True, horizontal=True)

    return wrapper, tree


def populate_table(tree: ttk.Treeview, rows: list[tuple]) -> None:
    """Clear a Treeview and insert rows with alternating row tags."""
    for item in tree.get_children():
        tree.delete(item)
    for index, values in enumerate(rows):
        tag = "even" if index % 2 == 0 else "odd"
        tree.insert("", "end", values=values, tags=(tag,))
