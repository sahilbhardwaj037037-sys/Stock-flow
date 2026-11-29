"""
Example configuration settings for Stock Flow.
Copy this file to `config.py` and update DB_CONFIG['password'] with your MySQL password.
"""

APP_NAME = "Stock Flow"
APP_TAGLINE = "Track. Manage. Flow."

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "YOUR_MYSQL_PASSWORD",
    "database": "stockflow_db",
}
