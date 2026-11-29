"""
Core inventory service for Stock Flow (Step 4).
Handles Stock In/Out with row-level locking (SELECT ... FOR UPDATE),
transaction history filtering & CSV export, and Dashboard analytics.
"""

import csv
from datetime import datetime

from db import DatabaseError, fetch_all, fetch_one, run_transaction
from theme import COLORS


def get_stock_status(quantity: int, reorder_level: int) -> tuple[str, str]:
    """
    Return (status_label, hex_color) for a given stock quantity and reorder level.
    Red = Out of Stock, Amber = Low Stock, Green = In Stock.
    """
    if quantity <= 0:
        return "Out of Stock", COLORS["danger"]
    if quantity <= reorder_level:
        return "Low Stock", COLORS["warning"]
    return "In Stock", COLORS["success"]


class _BusinessRuleError(Exception):
    """Internal exception to trigger transaction rollback with a friendly message."""


def record_stock_movement(
    product_id: int | None,
    user_id: int | None,
    move_type: str,
    qty_str: str,
    note: str,
) -> tuple[bool, dict | str]:
    """
    Atomically update product quantity and insert a stock_transactions record.
    Uses SELECT ... FOR UPDATE to lock the product row during the transaction.
    """
    if product_id is None:
        return False, "Please select a product."

    clean_type = move_type.strip().upper()
    if clean_type not in ("IN", "OUT"):
        return False, "Transaction type must be IN or OUT."

    # Validate quantity is a whole number > 0
    raw_qty = qty_str.strip()
    if not raw_qty:
        return False, "Please enter a quantity."
    try:
        qty = int(raw_qty)
    except ValueError:
        return False, "Quantity must be a whole number (e.g. 5)."
    if qty <= 0:
        return False, "Quantity must be greater than zero."

    clean_note = note.strip()

    def _tx(cursor):
        cursor.execute(
            """
            SELECT id, name, quantity, reorder_level, is_active
            FROM products
            WHERE id = %s
            FOR UPDATE
            """,
            (product_id,),
        )
        product = cursor.fetchone()
        if product is None or product["is_active"] != 1:
            raise _BusinessRuleError("Selected product is no longer active.")

        current_qty = int(product["quantity"])
        if clean_type == "IN":
            new_qty = current_qty + qty
        else:
            if qty > current_qty:
                raise _BusinessRuleError(
                    f"Cannot remove {qty} unit(s) of '{product['name']}'. "
                    f"Only {current_qty} unit(s) currently in stock."
                )
            new_qty = current_qty - qty

        cursor.execute(
            "UPDATE products SET quantity = %s WHERE id = %s",
            (new_qty, product_id),
        )
        cursor.execute(
            """
            INSERT INTO stock_transactions (product_id, user_id, type, quantity, note)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (product_id, user_id, clean_type, qty, clean_note),
        )
        return {
            "product_id": product_id,
            "product_name": product["name"],
            "new_quantity": new_qty,
            "reorder_level": int(product["reorder_level"]),
        }

    try:
        result = run_transaction(_tx)
        return True, result
    except _BusinessRuleError as err:
        return False, str(err)
    except DatabaseError as err:
        return False, str(err)


def list_all_products_for_history() -> tuple[bool, list | str]:
    """Return all products (including archived) so old transactions can be filtered."""
    try:
        rows = fetch_all(
            """
            SELECT id, sku, name, is_active
            FROM products
            ORDER BY name ASC
            """
        )
        return True, rows
    except DatabaseError as err:
        return False, str(err)


def list_transactions(
    product_id: int | None = None,
    move_type: str = "ALL",
    date_str: str = "",
    limit: int | None = None,
) -> tuple[bool, list | str]:
    """
    Fetch stock transactions (including archived products) with optional filters.
    date_str, if non-empty, must be YYYY-MM-DD.
    """
    clean_date = date_str.strip()
    if clean_date:
        try:
            datetime.strptime(clean_date, "%Y-%m-%d")
        except ValueError:
            return False, "Date filter must be in YYYY-MM-DD format (e.g. 2026-11-29)."

    query = """
        SELECT t.id,
               t.created_at,
               p.sku,
               p.name AS product_name,
               p.is_active AS product_active,
               t.type,
               t.quantity,
               COALESCE(t.note, '') AS note,
               COALESCE(u.full_name, 'System') AS user_name
        FROM stock_transactions t
        INNER JOIN products p ON t.product_id = p.id
        LEFT JOIN users u ON t.user_id = u.id
        WHERE 1 = 1
    """
    params = []

    if product_id is not None:
        query += " AND t.product_id = %s"
        params.append(product_id)

    clean_type = move_type.strip().upper()
    if clean_type in ("IN", "OUT"):
        query += " AND t.type = %s"
        params.append(clean_type)

    if clean_date:
        query += " AND DATE(t.created_at) = %s"
        params.append(clean_date)

    query += " ORDER BY t.created_at DESC, t.id DESC"

    if limit is not None:
        query += " LIMIT %s"
        params.append(int(limit))

    try:
        return True, fetch_all(query, tuple(params))
    except DatabaseError as err:
        return False, str(err)


def export_transactions_csv(filepath: str, rows: list[dict]) -> tuple[bool, str]:
    """Export filtered transaction rows to a CSV file using the built-in csv module."""
    try:
        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Date & Time", "SKU", "Product", "Type", "Quantity", "User", "Note"])
            for r in rows:
                product_label = r["product_name"]
                if r.get("product_active") == 0:
                    product_label += " (Archived)"
                writer.writerow([
                    r["id"],
                    str(r["created_at"]),
                    r["sku"],
                    product_label,
                    r["type"],
                    r["quantity"],
                    r["user_name"],
                    r["note"],
                ])
        return True, f"Exported {len(rows)} transaction(s) to CSV."
    except OSError as err:
        return False, f"Could not write CSV file: {err}"


def get_dashboard_summary() -> tuple[bool, dict | str]:
    """
    Fetch Dashboard KPIs (active products only), low-stock list,
    stock-by-category totals, and recent 10 transactions.
    """
    try:
        kpis = fetch_one(
            """
            SELECT
                COUNT(*) AS total_products,
                COALESCE(SUM(quantity), 0) AS total_units,
                COALESCE(SUM(price * quantity), 0) AS total_value,
                COALESCE(SUM(CASE WHEN quantity <= reorder_level THEN 1 ELSE 0 END), 0) AS low_stock_count
            FROM products
            WHERE is_active = 1
            """
        )

        low_stock_items = fetch_all(
            """
            SELECT id, sku, name, quantity, reorder_level
            FROM products
            WHERE is_active = 1 AND quantity <= reorder_level
            ORDER BY quantity ASC, name ASC
            """
        )

        category_stock = fetch_all(
            """
            SELECT COALESCE(c.name, 'Uncategorized') AS category_name,
                   COALESCE(SUM(p.quantity), 0) AS total_units
            FROM categories c
            LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
            GROUP BY c.id, c.name
            ORDER BY total_units DESC, category_name ASC
            """
        )

        ok_tx, recent_tx = list_transactions(limit=10)
        if not ok_tx:
            return False, recent_tx

        return True, {
            "kpis": kpis or {
                "total_products": 0,
                "total_units": 0,
                "total_value": 0,
                "low_stock_count": 0,
            },
            "low_stock_items": low_stock_items,
            "category_stock": category_stock,
            "recent_transactions": recent_tx,
        }
    except DatabaseError as err:
        return False, str(err)
