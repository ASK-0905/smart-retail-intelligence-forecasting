-- =====================================================================
-- Stage 3: Normalized Operational Schema for PostgreSQL
-- Smart Retail Intelligence & Demand Forecasting System
-- =====================================================================

-- 1. Stores table
CREATE TABLE IF NOT EXISTS stores (
    store_nbr   INTEGER PRIMARY KEY,
    city        VARCHAR(100) NOT NULL,
    state       VARCHAR(100) NOT NULL,
    store_type  CHAR(1) NOT NULL,
    cluster     INTEGER NOT NULL CHECK (cluster > 0)
);

-- 2. Products table (unique product families)
CREATE TABLE IF NOT EXISTS products (
    product_id  SERIAL PRIMARY KEY,
    family      VARCHAR(100) UNIQUE NOT NULL,
    category    VARCHAR(100) DEFAULT 'Retail'
);

-- 3. Holidays table
CREATE TABLE IF NOT EXISTS holidays (
    holiday_id   SERIAL PRIMARY KEY,
    date         DATE NOT NULL,
    holiday_type VARCHAR(50) NOT NULL,
    locale       VARCHAR(50) NOT NULL,
    locale_name  VARCHAR(100) NOT NULL,
    description  VARCHAR(255),
    transferred  BOOLEAN NOT NULL DEFAULT FALSE
);

-- 4. Sales table (operational daily sales facts)
CREATE TABLE IF NOT EXISTS sales (
    sale_id     BIGINT PRIMARY KEY,
    date        DATE NOT NULL,
    store_nbr   INTEGER NOT NULL REFERENCES stores(store_nbr),
    product_id  INTEGER NOT NULL REFERENCES products(product_id),
    sales       NUMERIC(12, 3) NOT NULL CHECK (sales >= 0),
    onpromotion INTEGER NOT NULL DEFAULT 0 CHECK (onpromotion >= 0)
);

-- 5. Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id SERIAL PRIMARY KEY,
    date           DATE NOT NULL,
    store_nbr      INTEGER NOT NULL REFERENCES stores(store_nbr),
    transactions   INTEGER NOT NULL CHECK (transactions >= 0),
    UNIQUE (date, store_nbr)
);

-- 6. Promotions table
CREATE TABLE IF NOT EXISTS promotions (
    promotion_id   SERIAL PRIMARY KEY,
    date           DATE NOT NULL,
    store_nbr      INTEGER NOT NULL REFERENCES stores(store_nbr),
    product_id     INTEGER NOT NULL REFERENCES products(product_id),
    items_on_promo INTEGER NOT NULL CHECK (items_on_promo >= 0),
    UNIQUE (date, store_nbr, product_id)
);

-- 7. Inventory table (current stock & planning parameters)
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id       SERIAL PRIMARY KEY,
    store_nbr          INTEGER NOT NULL REFERENCES stores(store_nbr),
    product_id         INTEGER NOT NULL REFERENCES products(product_id),
    current_stock      NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (current_stock >= 0),
    incoming_po_qty    NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (incoming_po_qty >= 0),
    lead_time_days     INTEGER NOT NULL DEFAULT 7 CHECK (lead_time_days > 0),
    safety_stock       NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (safety_stock >= 0),
    last_updated       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (store_nbr, product_id)
);

-- Performance indexes for frequent time-series & join queries
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(date);
CREATE INDEX IF NOT EXISTS idx_sales_store_date ON sales(store_nbr, date);
CREATE INDEX IF NOT EXISTS idx_sales_product_date ON sales(product_id, date);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_holidays_date ON holidays(date);
