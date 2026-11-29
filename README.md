# Stock Flow

**Track. Manage. Flow.**

A desktop Inventory Management System built with **Python 3**, **Tkinter/ttk**, and **MySQL** (`stockflow_db`).

## Setup Instructions

1. **Create and activate a virtual environment, then install dependencies:**
   ```zsh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Initialize the MySQL database (`stockflow_db`):**
   ```zsh
   mysql -u root -p < schema.sql
   ```

3. **Configure database credentials:**
   ```zsh
   cp config.example.py config.py
   ```
   Open `config.py` and set `DB_CONFIG["password"]` to your local MySQL password.

4. **Test the database connection:**
   ```zsh
   python3 main.py --test-db
   ```

5. **Run Stock Flow:**
   ```zsh
   python3 main.py
   ```
