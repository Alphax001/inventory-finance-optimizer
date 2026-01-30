-- Create the inventory database
CREATE DATABASE inventory_db;

-- Connect to the database
\c inventory_db;

-- Create inventory table
CREATE TABLE IF NOT EXISTS inventory (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(100) NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0,
    unit_price DECIMAL(10, 2) NOT NULL,
    reorder_level INTEGER NOT NULL DEFAULT 10,
    supplier VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index on SKU for faster lookups
CREATE INDEX idx_inventory_sku ON inventory(sku);

-- Create index on category
CREATE INDEX idx_inventory_category ON inventory(category);

-- Insert sample data
INSERT INTO inventory (name, sku, category, quantity, unit_price, reorder_level, supplier) VALUES
    ('Laptop Dell XPS 13', 'LAP-DELL-001', 'Electronics', 15, 1299.99, 5, 'Dell Inc'),
    ('Wireless Mouse', 'ACC-MOUSE-001', 'Accessories', 50, 29.99, 20, 'Logitech'),
    ('USB-C Cable', 'ACC-CABLE-001', 'Accessories', 100, 12.99, 30, 'Anker'),
    ('Monitor 27"', 'MON-DELL-001', 'Electronics', 8, 399.99, 3, 'Dell Inc'),
    ('Keyboard Mechanical', 'ACC-KEY-001', 'Accessories', 25, 89.99, 10, 'Corsair');

-- Create a function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_inventory_updated_at BEFORE UPDATE ON inventory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create sales_transactions table for historical sales data
CREATE TABLE IF NOT EXISTS sales_transactions (
    id SERIAL PRIMARY KEY,
    transaction_id VARCHAR(100),
    date DATE NOT NULL,
    sku VARCHAR(100) NOT NULL,
    quantity INTEGER NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sku) REFERENCES inventory(sku) ON DELETE CASCADE
);

-- Create indexes for sales_transactions
CREATE INDEX idx_sales_date ON sales_transactions(date);
CREATE INDEX idx_sales_sku ON sales_transactions(sku);
CREATE INDEX idx_sales_transaction_id ON sales_transactions(transaction_id);

-- Create inventory_status table for detailed inventory tracking
CREATE TABLE IF NOT EXISTS inventory_status (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(100) UNIQUE NOT NULL,
    current_stock INTEGER NOT NULL DEFAULT 0,
    expiry_date DATE,
    lead_time INTEGER NOT NULL DEFAULT 7,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sku) REFERENCES inventory(sku) ON DELETE CASCADE
);

-- Create index on inventory_status
CREATE INDEX idx_inventory_status_sku ON inventory_status(sku);
CREATE INDEX idx_inventory_status_expiry ON inventory_status(expiry_date);

-- Create results_summary table for analysis results
CREATE TABLE IF NOT EXISTS results_summary (
    id SERIAL PRIMARY KEY,
    analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sku VARCHAR(100) NOT NULL,
    forecasted_demand DECIMAL(10, 2),
    reorder_point DECIMAL(10, 2),
    safety_stock DECIMAL(10, 2),
    expiry_risk_score INTEGER,
    suggested_order_quantity DECIMAL(10, 2),
    FOREIGN KEY (sku) REFERENCES inventory(sku) ON DELETE CASCADE
);

-- Create index on results_summary
CREATE INDEX idx_results_sku ON results_summary(sku);
CREATE INDEX idx_results_date ON results_summary(analysis_date);

-- Insert sample sales transactions
INSERT INTO sales_transactions (transaction_id, date, sku, quantity, price) VALUES
    ('TXN-001', CURRENT_DATE - INTERVAL '30 days', 'LAP-DELL-001', 2, 1299.99),
    ('TXN-002', CURRENT_DATE - INTERVAL '25 days', 'ACC-MOUSE-001', 5, 29.99),
    ('TXN-003', CURRENT_DATE - INTERVAL '20 days', 'ACC-CABLE-001', 10, 12.99),
    ('TXN-004', CURRENT_DATE - INTERVAL '15 days', 'LAP-DELL-001', 1, 1299.99),
    ('TXN-005', CURRENT_DATE - INTERVAL '10 days', 'MON-DELL-001', 2, 399.99),
    ('TXN-006', CURRENT_DATE - INTERVAL '5 days', 'ACC-KEY-001', 3, 89.99);

-- Initialize inventory_status from inventory
INSERT INTO inventory_status (sku, current_stock, expiry_date, lead_time)
SELECT sku, quantity, CURRENT_DATE + INTERVAL '60 days', 7
FROM inventory;
