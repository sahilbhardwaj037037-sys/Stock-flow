-- Stock Flow Database Schema
-- Creates the stockflow_db database, tables, constraints, and sample data.

CREATE DATABASE IF NOT EXISTS stockflow_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE stockflow_db;

-- 1. Users table for login and audit tracking
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    salt VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Product categories
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

-- 3. Suppliers
CREATE TABLE IF NOT EXISTS suppliers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(25),
    email VARCHAR(120),
    address VARCHAR(255)
);

-- 4. Products
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sku VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    category_id INT,
    supplier_id INT,
    price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    quantity INT NOT NULL DEFAULT 0,
    reorder_level INT NOT NULL DEFAULT 5,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories(id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_products_supplier
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_products_price CHECK (price >= 0),
    CONSTRAINT chk_products_quantity CHECK (quantity >= 0),
    CONSTRAINT chk_products_reorder CHECK (reorder_level >= 0)
);

-- 5. Stock IN / OUT transaction log
CREATE TABLE IF NOT EXISTS stock_transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    user_id INT,
    type ENUM('IN', 'OUT') NOT NULL,
    quantity INT NOT NULL,
    note VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_transactions_product
        FOREIGN KEY (product_id) REFERENCES products(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_transactions_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_transactions_quantity CHECK (quantity > 0)
);

-- Sample Categories
INSERT IGNORE INTO categories (name) VALUES
    ('Electronics'),
    ('Office Supplies'),
    ('Furniture'),
    ('Accessories');

-- Sample Suppliers
INSERT IGNORE INTO suppliers (name, phone, email, address) VALUES
    ('TechSource Distributors', '9876543210', 'sales@techsource.example', '14 MG Road, Bengaluru'),
    ('PaperTrail Co.', '9812345678', 'orders@papertrail.example', '22 Park Street, Kolkata'),
    ('WorkSpace Furnishings', '9900112233', 'hello@workspace.example', '88 Link Road, Mumbai');

-- Sample Products
INSERT IGNORE INTO products (sku, name, category_id, supplier_id, price, quantity, reorder_level, is_active) VALUES
    ('EL-1001', 'Wireless Mouse', 1, 1, 799.00, 25, 8, 1),
    ('EL-1002', 'Mechanical Keyboard', 1, 1, 2499.00, 4, 5, 1),
    ('OF-2001', 'A4 Copy Paper (500 Sheets)', 2, 2, 320.00, 40, 10, 1),
    ('OF-2002', 'Gel Pen Pack (10 pcs)', 2, 2, 150.00, 3, 10, 1),
    ('FN-3001', 'Ergonomic Desk Chair', 3, 3, 6500.00, 7, 3, 1),
    ('AC-4001', 'USB-C Hub 6-in-1', 4, 1, 1499.00, 12, 5, 1);
