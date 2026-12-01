
-- Group 7 - Prairie Pantry Grocers
-- Retail Data Warehouse Schema

CREATE SCHEMA IF NOT EXISTS dw;


-- 1. Date Dimension
CREATE TABLE IF NOT EXISTS dw.dim_date (
    full_date DATE PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    week_start DATE NOT NULL
);


-- 2. Store Dimension
CREATE TABLE IF NOT EXISTS dw.dim_store (
    store_code VARCHAR(10) PRIMARY KEY,
    store_name VARCHAR(100) NOT NULL,
    region VARCHAR(50) NOT NULL
);


-- 3. Product Dimension
CREATE TABLE IF NOT EXISTS dw.dim_product (
    product_code VARCHAR(10) PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    supplier VARCHAR(100) NOT NULL,
    unit_cost NUMERIC(10, 2) NOT NULL CHECK (unit_cost >= 0),
    list_price NUMERIC(10, 2) NOT NULL CHECK (list_price >= 0)
);


-- 4. Customer Dimension
CREATE TABLE IF NOT EXISTS dw.dim_customer (
    customer_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    loyalty_tier VARCHAR(20) NOT NULL,
    joined_date DATE NOT NULL
);


-- 5. Sales Fact
CREATE TABLE IF NOT EXISTS dw.fact_sales (
    sale_line_id INTEGER PRIMARY KEY,

    sale_date DATE NOT NULL,
    store_code VARCHAR(10) NOT NULL,
    product_code VARCHAR(10) NOT NULL,
    customer_id INTEGER NOT NULL,
    receipt_no INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity <> 0),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    net_sales NUMERIC(12, 2) NOT NULL,
    FOREIGN KEY (sale_date)
        REFERENCES dw.dim_date(full_date),
    FOREIGN KEY (store_code)
        REFERENCES dw.dim_store(store_code),
    FOREIGN KEY (product_code)
        REFERENCES dw.dim_product(product_code),
    FOREIGN KEY (customer_id)
        REFERENCES dw.dim_customer(customer_id),
    CHECK (net_sales = quantity * unit_price)
);


-- 6. Inventory Fact
CREATE TABLE IF NOT EXISTS dw.fact_inventory (
    snapshot_date DATE NOT NULL,
    store_code VARCHAR(10) NOT NULL,
    product_code VARCHAR(10) NOT NULL,
    on_hand INTEGER NOT NULL CHECK (on_hand >= 0),
    reorder_point INTEGER NOT NULL CHECK (reorder_point >= 0),
    units_restocked INTEGER NOT NULL CHECK (units_restocked >= 0),

    PRIMARY KEY (snapshot_date, store_code, product_code),
    FOREIGN KEY (snapshot_date)
        REFERENCES dw.dim_date(full_date),
    FOREIGN KEY (store_code)
        REFERENCES dw.dim_store(store_code),
    FOREIGN KEY (product_code)
        REFERENCES dw.dim_product(product_code)
);
