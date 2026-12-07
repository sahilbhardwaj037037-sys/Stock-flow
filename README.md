# Stock Flow

**Track. Manage. Flow.**

A desktop Inventory Management System built with **Python 3**, **Tkinter/ttk**, and **MySQL** (`stockflow_db`).

---

## Features

- **Authentication:** Split-pane Login/Signup screen with smooth sliding transition, PBKDF2-HMAC-SHA256 password hashing with a random salt per user, Show/Hide password toggle, and Enter/Esc keyboard shortcuts.
- **Dashboard:** Live KPI cards (Active Products, Total Units, Total Stock Value, Low-Stock Items) with count-up animations, color + text low-stock alerts (`In Stock`, `Low Stock`, `Out of Stock`), animated category bar chart on `tk.Canvas`, recent 10 transactions, and two-finger trackpad scrolling.
- **Products, Categories & Suppliers:** Full CRUD with search by Name/SKU, category filter, column sorting, soft delete (`is_active = 0`) to preserve transaction history, and safe deletion blocking when categories/suppliers are in use.
- **Stock In / Out:** Atomic stock adjustments using MySQL transactions with row locking (`SELECT ... FOR UPDATE`), preventing negative stock and logging every movement.
- **History & CSV Export:** Filterable audit log (by product, type, and `YYYY-MM-DD` date) including archived products, with CSV export using Python's built-in `csv` module.
- **Polish & Accessibility:** Custom `ThemedButton` (reliable white-on-teal rendering on macOS Light & Dark mode), smooth `after()` animations, toast notifications, and empty-state messages.

---

## Folder Structure

```text
OGSTOCKFLOW/
├── main.py                  # App entry point, window centering, and --test-db CLI check
├── config.py                # Local MySQL credentials (git-ignored)
├── config.example.py        # Template config file to copy to config.py
├── setup_database.py        # Cross-platform script to initialize stockflow_db from schema.sql
├── db.py                    # MySQL connection, parameterized queries, and transactions
├── auth.py                  # Password hashing (PBKDF2) and user registration/login
├── master_data.py           # CRUD for products, categories, and suppliers
├── inventory_service.py     # Stock In/Out locking, history filters, CSV export, dashboard KPIs
├── theme.py                 # Centralized colors, fonts, spacing, and ThemedButton
├── schema.sql               # Creates stockflow_db, tables, constraints, and sample data
├── requirements.txt         # External dependency (mysql-connector-python)
├── README.md                # Project documentation and viva guide
└── ui/
    ├── __init__.py
    ├── animations.py        # after()-based fade-in, count-up, bar growth, and toasts
    ├── auth_view.py         # Split-pane Login/Signup UI
    ├── main_shell.py        # Sidebar navigation with sliding active indicator
    ├── dashboard_view.py    # Scrollable KPIs, alerts, bar chart, and recent transactions
    ├── products_view.py     # Products table, search/filter, and add/edit dialogs
    ├── categories_view.py   # Categories table and add/edit dialogs
    ├── suppliers_view.py    # Suppliers table and add/edit dialogs
    ├── stock_view.py        # Stock In/Out form with live stock preview
    ├── history_view.py      # Transaction history table, filters, and CSV export
    ├── table_helper.py      # Styled ttk.Treeview with scrollbars, sorting, and empty state
    └── scroll_helper.py     # Cross-platform trackpad (<TouchpadScroll>) & mouse-wheel scrolling
```

---

## Mac App (Pre-built Release)

A standalone macOS app bundle (`StockFlow-macOS-arm64-v1.1.0.zip`) is available on the **GitHub Releases** page.

- **Supported Macs:** Apple Silicon (**`arm64`** — M1, M2, M3, M4 series) running macOS. *(Intel `x86_64` Macs can run from source using the macOS Setup steps below, or build locally with `./build_mac_app.sh`.)*
- **Prerequisite:** **MySQL Server 8.0+** must already be installed and running on your Mac (`localhost:3306`).
- **How to Download & Install:**
  1. Download `StockFlow-macOS-arm64-v1.1.0.zip` from the GitHub Release assets.
  2. Double-click the `.zip` file to extract **`Stock Flow.app`** (optionally drag it into your `Applications` folder).
- **Opening an Unsigned App on macOS (Gatekeeper):**
  1. **Right-click** (or Control-click) **`Stock Flow.app`** and choose **Open** (do not double-click on the first launch).
  2. In the macOS security prompt, click **Open** to allow it to run.
- **First-Run Setup:** On first launch, enter your MySQL host, port, user, password, and database name (`stockflow_db`) and click **Test Connection**. Stock Flow will automatically create the database and tables and save your settings to `~/Library/Application Support/StockFlow/config.json`.

---

## Setup Instructions (Run from Source)

### Prerequisites
- **Python 3.10+** (includes Tkinter; on macOS, download from [python.org](https://www.python.org/downloads/) or install via Homebrew; on Windows, check **"Add python.exe to PATH"** during installation).
- **MySQL Server 8.0+** (running locally on `localhost:3306`).

---

### macOS Setup

1. **Clone the repository and enter the project folder:**
   ```zsh
   git clone https://github.com/sahilbhardwaj037037-sys/Stock-flow.git
   cd Stock-flow
   ```

2. **Create and activate a virtual environment, then install dependencies:**
   ```zsh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure database credentials:**
   ```zsh
   cp config.example.py config.py
   ```
   Open `config.py` and set `DB_CONFIG["password"]` to your MySQL password (use `""` if your local `root` user has no password).

4. **Set up the database (`stockflow_db`):**
   ```zsh
   python3 setup_database.py
   ```

5. **Test the connection and run Stock Flow:**
   ```zsh
   python3 main.py --test-db
   python3 main.py
   ```

---

### Windows Setup (Command Prompt / PowerShell)

1. **Clone the repository and enter the project folder:**
   ```bat
   git clone https://github.com/sahilbhardwaj037037-sys/Stock-flow.git
   cd Stock-flow
   ```

2. **Create and activate a virtual environment, then install dependencies:**
   ```bat
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure database credentials:**
   ```bat
   copy config.example.py config.py
   ```
   Open `config.py` and set `DB_CONFIG["password"]` to your MySQL password.

4. **Set up the database (`stockflow_db`):**
   ```bat
   python setup_database.py
   ```

5. **Test the connection and run Stock Flow:**
   ```bat
   python main.py --test-db
   python main.py
   ```

---

## Database Schema & Table Relationships (`stockflow_db`)

- **`users`** (`id` PK, `full_name`, `username` UNIQUE, `password_hash`, `salt`, `created_at`)
- **`categories`** (`id` PK, `name` UNIQUE)
- **`suppliers`** (`id` PK, `name` UNIQUE, `phone`, `email`, `address`)
- **`products`** (`id` PK, `sku` UNIQUE, `name`, `category_id` FK → `categories.id`, `supplier_id` FK → `suppliers.id`, `price`, `quantity`, `reorder_level`, `is_active`, `created_at`)
- **`stock_transactions`** (`id` PK, `product_id` FK → `products.id`, `user_id` FK → `users.id`, `type` ENUM `'IN'/'OUT'`, `quantity`, `note`, `created_at`)

**Relationships:**
- One **Category** → Many **Products** (`ON DELETE SET NULL`, blocked in app if products exist).
- One **Supplier** → Many **Products** (`ON DELETE SET NULL`, blocked in app if products exist).
- One **Product** → Many **Stock Transactions** (`ON DELETE CASCADE`, preserved in app via soft-delete `is_active = 0`).
- One **User** → Many **Stock Transactions** (`ON DELETE SET NULL`).

---

## 10 Likely Viva Questions & Answers

1. **Why did you use parameterized SQL queries (`%s`) instead of f-strings?**
   Parameterized queries separate SQL code from user data, preventing SQL injection attacks and safely handling quotes or special characters.

2. **How are user passwords stored securely in `stockflow_db`?**
   Passwords are never stored in plain text. `auth.py` generates a unique random 16-byte salt per user (`secrets.token_hex`) and hashes the password with `hashlib.pbkdf2_hmac('sha256', ..., 100_000)`.

3. **Why does deleting a product set `is_active = 0` instead of running `DELETE FROM products`?**
   Soft-deleting preserves historical `stock_transactions` so past audit logs and reports remain accurate even after a product is discontinued.

4. **How do you prevent negative stock or race conditions during Stock Out?**
   `record_stock_movement()` wraps the check, `UPDATE products`, and `INSERT INTO stock_transactions` in one database transaction using `SELECT ... FOR UPDATE` to lock the product row. If `OUT` exceeds current stock or any query fails, the transaction rolls back.

5. **Why can't a new product start with an arbitrary quantity on the Products page?**
   Starting new products at `quantity = 0` and changing stock only through **Stock In/Out** guarantees every unit in inventory has a matching audit record in `stock_transactions`.

6. **Why does the app block deleting a category or supplier that has products?**
   Blocking deletion in `master_data.py` (with a clear explanation) prevents accidentally leaving products uncategorized or without a supplier.

7. **Why did you build a custom `ThemedButton` instead of using `ttk.Button`?**
   On macOS, native/ttk buttons often ignore custom background and foreground colors, making white text on teal invisible. `ThemedButton` uses `tk.Frame` + `tk.Label` so colors, hover transitions, focus rings, and Enter/Space shortcuts work identically on macOS, Windows, and Linux.

8. **Why do animations use `after()` instead of `time.sleep()`?**
   `time.sleep()` freezes Tkinter's main event loop and makes the window unresponsive. `after()` schedules non-blocking frames and lets us cancel pending animations cleanly on page switches or logout.

9. **How does two-finger trackpad scrolling work on macOS in Tk 9.0?**
   Tk 9.0 emits `<TouchpadScroll>` with packed deltas decoded via `tk::PreciseScrollDeltas`. `ui/scroll_helper.py` handles both `<TouchpadScroll>` (Tk 9.0+) and `<MouseWheel>` (Tk 8.6+ / Windows / macOS) without double-scrolling `ttk.Treeview`.

10. **What happens if the MySQL server stops or credentials are wrong?**
    `db.py` catches `mysql.connector.Error`, rolls back any open transaction, and raises a friendly `DatabaseError` caught by the UI so the app shows an error message instead of crashing.
