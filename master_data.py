"""
Master data service for Stock Flow (Products, Categories, Suppliers).
All SQL queries are parameterized and return (ok, data_or_error) tuples
so the UI never crashes on bad input or database errors.
"""

from db import DatabaseError, execute_query, fetch_all, fetch_one


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

def list_categories() -> tuple[bool, list | str]:
    """Return all categories with the count of active products in each."""
    try:
        rows = fetch_all(
            """
            SELECT c.id, c.name, COUNT(p.id) AS product_count
            FROM categories c
            LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
            GROUP BY c.id, c.name
            ORDER BY c.name ASC
            """
        )
        return True, rows
    except DatabaseError as err:
        return False, str(err)


def create_category(name: str) -> tuple[bool, int | str]:
    clean = name.strip()
    if not clean:
        return False, "Category name is required."
    try:
        existing = fetch_one(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s)", (clean,)
        )
        if existing:
            return False, f"Category '{clean}' already exists."
        cat_id = execute_query("INSERT INTO categories (name) VALUES (%s)", (clean,))
        return True, cat_id
    except DatabaseError as err:
        return False, str(err)


def update_category(cat_id: int, name: str) -> tuple[bool, str]:
    clean = name.strip()
    if not clean:
        return False, "Category name is required."
    try:
        existing = fetch_one(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s) AND id != %s",
            (clean, cat_id),
        )
        if existing:
            return False, f"Category '{clean}' already exists."
        execute_query("UPDATE categories SET name = %s WHERE id = %s", (clean, cat_id))
        return True, "Category updated."
    except DatabaseError as err:
        return False, str(err)


def delete_category(cat_id: int) -> tuple[bool, str]:
    """Delete a category only if no products reference it."""
    try:
        usage = fetch_one(
            "SELECT COUNT(*) AS cnt FROM products WHERE category_id = %s",
            (cat_id,),
        )
        count = usage["cnt"] if usage else 0
        if count > 0:
            return (
                False,
                f"Cannot delete this category because {count} product(s) still use it. "
                "Reassign those products to another category first.",
            )
        execute_query("DELETE FROM categories WHERE id = %s", (cat_id,))
        return True, "Category deleted."
    except DatabaseError as err:
        return False, str(err)


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------

def list_suppliers() -> tuple[bool, list | str]:
    """Return all suppliers with the count of active products from each."""
    try:
        rows = fetch_all(
            """
            SELECT s.id, s.name, COALESCE(s.phone, '') AS phone,
                   COALESCE(s.email, '') AS email, COALESCE(s.address, '') AS address,
                   COUNT(p.id) AS product_count
            FROM suppliers s
            LEFT JOIN products p ON p.supplier_id = s.id AND p.is_active = 1
            GROUP BY s.id, s.name, s.phone, s.email, s.address
            ORDER BY s.name ASC
            """
        )
        return True, rows
    except DatabaseError as err:
        return False, str(err)


def create_supplier(name: str, phone: str, email: str, address: str) -> tuple[bool, int | str]:
    clean_name = name.strip()
    if not clean_name:
        return False, "Supplier name is required."
    try:
        existing = fetch_one(
            "SELECT id FROM suppliers WHERE LOWER(name) = LOWER(%s)", (clean_name,)
        )
        if existing:
            return False, f"Supplier '{clean_name}' already exists."
        sup_id = execute_query(
            "INSERT INTO suppliers (name, phone, email, address) VALUES (%s, %s, %s, %s)",
            (clean_name, phone.strip(), email.strip(), address.strip()),
        )
        return True, sup_id
    except DatabaseError as err:
        return False, str(err)


def update_supplier(
    sup_id: int, name: str, phone: str, email: str, address: str
) -> tuple[bool, str]:
    clean_name = name.strip()
    if not clean_name:
        return False, "Supplier name is required."
    try:
        existing = fetch_one(
            "SELECT id FROM suppliers WHERE LOWER(name) = LOWER(%s) AND id != %s",
            (clean_name, sup_id),
        )
        if existing:
            return False, f"Supplier '{clean_name}' already exists."
        execute_query(
            """
            UPDATE suppliers
            SET name = %s, phone = %s, email = %s, address = %s
            WHERE id = %s
            """,
            (clean_name, phone.strip(), email.strip(), address.strip(), sup_id),
        )
        return True, "Supplier updated."
    except DatabaseError as err:
        return False, str(err)


def delete_supplier(sup_id: int) -> tuple[bool, str]:
    """Delete a supplier only if no products reference it."""
    try:
        usage = fetch_one(
            "SELECT COUNT(*) AS cnt FROM products WHERE supplier_id = %s",
            (sup_id,),
        )
        count = usage["cnt"] if usage else 0
        if count > 0:
            return (
                False,
                f"Cannot delete this supplier because {count} product(s) still reference it. "
                "Reassign those products to another supplier first.",
            )
        execute_query("DELETE FROM suppliers WHERE id = %s", (sup_id,))
        return True, "Supplier deleted."
    except DatabaseError as err:
        return False, str(err)


# ---------------------------------------------------------------------------
# Products (soft-delete sets is_active = 0; quantity starts at 0)
# ---------------------------------------------------------------------------

def list_products(search: str = "", category_id: int | None = None) -> tuple[bool, list | str]:
    """Return active products filtered by optional search term (name/SKU) and category."""
    query = """
        SELECT p.id, p.sku, p.name, p.category_id, p.supplier_id,
               COALESCE(c.name, 'Uncategorized') AS category_name,
               COALESCE(s.name, 'No Supplier') AS supplier_name,
               p.price, p.quantity, p.reorder_level
        FROM products p
        LEFT JOIN categories c ON p.category_id = c.id
        LEFT JOIN suppliers s ON p.supplier_id = s.id
        WHERE p.is_active = 1
    """
    params = []

    clean_search = search.strip()
    if clean_search:
        query += " AND (p.name LIKE %s OR p.sku LIKE %s)"
        like_term = f"%{clean_search}%"
        params.extend([like_term, like_term])

    if category_id is not None:
        query += " AND p.category_id = %s"
        params.append(category_id)

    query += " ORDER BY p.name ASC"

    try:
        return True, fetch_all(query, tuple(params))
    except DatabaseError as err:
        return False, str(err)


def _validate_product_fields(
    sku: str, name: str, price_str: str, reorder_str: str
) -> tuple[bool, tuple[str, str, float, int] | str]:
    clean_sku = sku.strip()
    clean_name = name.strip()
    if not clean_sku:
        return False, "SKU is required."
    if not clean_name:
        return False, "Product name is required."

    try:
        price = float(price_str.strip())
    except ValueError:
        return False, "Price must be a valid number."
    if price < 0:
        return False, "Price cannot be negative."

    try:
        reorder_level = int(reorder_str.strip())
    except ValueError:
        return False, "Reorder level must be a whole number."
    if reorder_level < 0:
        return False, "Reorder level cannot be negative."

    return True, (clean_sku, clean_name, round(price, 2), reorder_level)


def create_product(
    sku: str,
    name: str,
    category_id: int | None,
    supplier_id: int | None,
    price_str: str,
    reorder_str: str,
) -> tuple[bool, int | str]:
    """Create a new active product with initial quantity = 0."""
    ok, validated = _validate_product_fields(sku, name, price_str, reorder_str)
    if not ok:
        return False, validated
    clean_sku, clean_name, price, reorder_level = validated

    try:
        existing = fetch_one(
            "SELECT id FROM products WHERE LOWER(sku) = LOWER(%s)", (clean_sku,)
        )
        if existing:
            return False, f"SKU '{clean_sku}' already exists."

        prod_id = execute_query(
            """
            INSERT INTO products
                (sku, name, category_id, supplier_id, price, quantity, reorder_level, is_active)
            VALUES (%s, %s, %s, %s, %s, 0, %s, 1)
            """,
            (clean_sku, clean_name, category_id, supplier_id, price, reorder_level),
        )
        return True, prod_id
    except DatabaseError as err:
        return False, str(err)


def update_product(
    product_id: int,
    sku: str,
    name: str,
    category_id: int | None,
    supplier_id: int | None,
    price_str: str,
    reorder_str: str,
) -> tuple[bool, str]:
    """Update product details without altering quantity."""
    ok, validated = _validate_product_fields(sku, name, price_str, reorder_str)
    if not ok:
        return False, validated
    clean_sku, clean_name, price, reorder_level = validated

    try:
        existing = fetch_one(
            "SELECT id FROM products WHERE LOWER(sku) = LOWER(%s) AND id != %s",
            (clean_sku, product_id),
        )
        if existing:
            return False, f"SKU '{clean_sku}' already exists."

        execute_query(
            """
            UPDATE products
            SET sku = %s, name = %s, category_id = %s, supplier_id = %s,
                price = %s, reorder_level = %s
            WHERE id = %s
            """,
            (clean_sku, clean_name, category_id, supplier_id, price, reorder_level, product_id),
        )
        return True, "Product updated."
    except DatabaseError as err:
        return False, str(err)


def delete_product(product_id: int) -> tuple[bool, str]:
    """Soft-delete a product by setting is_active = 0 so its history is preserved."""
    try:
        execute_query("UPDATE products SET is_active = 0 WHERE id = %s", (product_id,))
        return True, "Product archived (is_active = 0)."
    except DatabaseError as err:
        return False, str(err)
