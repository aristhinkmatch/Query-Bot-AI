-- Create departments table
CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    budget DECIMAL(12, 2),
    location VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create employees table with department relationship
CREATE TABLE IF NOT EXISTS employees (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    salary DECIMAL(10, 2),
    hire_date DATE,
    position VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create product categories with hierarchy
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    parent_id INTEGER REFERENCES categories(id),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create sales transactions table
CREATE TABLE IF NOT EXISTS sales_transactions (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    user_id INTEGER REFERENCES users(id),
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10, 2),
    total_amount DECIMAL(10, 2),
    discount_amount DECIMAL(10, 2) DEFAULT 0,
    sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    payment_method VARCHAR(20),
    status VARCHAR(20) DEFAULT 'completed'
);

-- Create product reviews table
CREATE TABLE IF NOT EXISTS product_reviews (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    user_id INTEGER REFERENCES users(id),
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    review_text TEXT,
    helpful_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create inventory movements table
CREATE TABLE IF NOT EXISTS inventory_movements (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    movement_type VARCHAR(20), -- 'in', 'out', 'adjustment'
    quantity INTEGER,
    reference_number VARCHAR(50),
    notes TEXT,
    movement_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create customer analytics table (time-series data)
CREATE TABLE IF NOT EXISTS customer_analytics (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    metric_name VARCHAR(50),
    metric_value DECIMAL(10, 2),
    recorded_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert departments
INSERT INTO departments (name, budget, location) VALUES
    ('Engineering', 2500000.00, 'San Francisco'),
    ('Sales', 1800000.00, 'New York'),
    ('Marketing', 1200000.00, 'Los Angeles'),
    ('Finance', 1500000.00, 'Chicago'),
    ('Human Resources', 800000.00, 'Boston'),
    ('Operations', 1000000.00, 'Seattle')
ON CONFLICT DO NOTHING;

-- Insert employees
INSERT INTO employees (first_name, last_name, email, department_id, salary, hire_date, position, is_active) VALUES
    ('Sarah', 'Connor', 'sarah.connor@company.com', 1, 125000.00, '2020-03-15', 'Senior Engineer', true),
    ('John', 'Wick', 'john.wick@company.com', 1, 145000.00, '2019-01-10', 'Lead Engineer', true),
    ('Emma', 'Stone', 'emma.stone@company.com', 2, 95000.00, '2021-06-01', 'Sales Manager', true),
    ('Michael', 'Jordan', 'michael.jordan@company.com', 2, 110000.00, '2020-09-15', 'Senior Sales Rep', true),
    ('Lisa', 'Simpson', 'lisa.simpson@company.com', 3, 85000.00, '2022-02-01', 'Marketing Specialist', true),
    ('Tony', 'Stark', 'tony.stark@company.com', 1, 165000.00, '2018-05-20', 'Engineering Director', true),
    ('Peter', 'Parker', 'peter.parker@company.com', 1, 95000.00, '2021-08-15', 'Junior Engineer', true),
    ('Bruce', 'Wayne', 'bruce.wayne@company.com', 4, 135000.00, '2019-11-01', 'Finance Manager', true),
    ('Diana', 'Prince', 'diana.prince@company.com', 5, 105000.00, '2020-04-10', 'HR Manager', true),
    ('Clark', 'Kent', 'clark.kent@company.com', 2, 88000.00, '2022-01-15', 'Sales Representative', true),
    ('Barry', 'Allen', 'barry.allen@company.com', 6, 92000.00, '2021-03-20', 'Operations Manager', true),
    ('Natasha', 'Romanoff', 'natasha.romanoff@company.com', 3, 78000.00, '2022-07-01', 'Marketing Associate', true),
    ('Steve', 'Rogers', 'steve.rogers@company.com', 1, 118000.00, '2020-06-15', 'Senior Engineer', true),
    ('Wanda', 'Maximoff', 'wanda.maximoff@company.com', 4, 89000.00, '2021-09-01', 'Financial Analyst', true),
    ('Thor', 'Odinson', 'thor.odinson@company.com', 2, 102000.00, '2020-12-01', 'Sales Manager', true)
ON CONFLICT (email) DO NOTHING;

-- Insert categories
INSERT INTO categories (name, parent_id, description) VALUES
    ('Electronics', NULL, 'Electronic devices and accessories'),
    ('Computers', 1, 'Desktop and laptop computers'),
    ('Mobile Devices', 1, 'Smartphones and tablets'),
    ('Accessories', 1, 'Electronic accessories'),
    ('Furniture', NULL, 'Office and home furniture'),
    ('Office Furniture', 5, 'Desks, chairs, and office storage'),
    ('Home Furniture', 5, 'Living room and bedroom furniture'),
    ('Appliances', NULL, 'Home and kitchen appliances'),
    ('Kitchen', 8, 'Kitchen appliances'),
    ('Stationery', NULL, 'Office supplies and stationery')
ON CONFLICT DO NOTHING;

-- Update products with categories
UPDATE products SET category = 'Computers' WHERE name = 'Laptop Pro';
UPDATE products SET category = 'Accessories' WHERE name IN ('Wireless Mouse', 'USB-C Cable', 'Bluetooth Speaker');
UPDATE products SET category = 'Office Furniture' WHERE name IN ('Office Chair', 'Standing Desk', 'Desk Lamp');
UPDATE products SET category = 'Kitchen' WHERE name = 'Coffee Maker';
UPDATE products SET category = 'Stationery' WHERE name IN ('Notebook Set', 'Pen Set');

-- Insert sales transactions (last 3 months)
INSERT INTO sales_transactions (product_id, user_id, quantity, unit_price, total_amount, discount_amount, sale_date, payment_method, status) VALUES
    (1, 1, 2, 1299.99, 2599.98, 100.00, '2025-08-15 10:30:00', 'credit_card', 'completed'),
    (2, 2, 5, 29.99, 149.95, 0.00, '2025-08-20 14:20:00', 'paypal', 'completed'),
    (3, 3, 1, 249.99, 249.99, 25.00, '2025-09-05 09:15:00', 'credit_card', 'completed'),
    (4, 4, 2, 599.99, 1199.98, 50.00, '2025-09-10 16:45:00', 'debit_card', 'completed'),
    (5, 5, 3, 89.99, 269.97, 0.00, '2025-09-15 11:30:00', 'credit_card', 'completed'),
    (1, 6, 1, 1299.99, 1299.99, 150.00, '2025-10-01 08:00:00', 'credit_card', 'completed'),
    (6, 7, 2, 79.99, 159.98, 10.00, '2025-10-05 13:20:00', 'paypal', 'completed'),
    (7, 8, 4, 39.99, 159.96, 0.00, '2025-10-10 15:10:00', 'credit_card', 'completed'),
    (2, 9, 10, 29.99, 299.90, 30.00, '2025-10-15 12:30:00', 'debit_card', 'completed'),
    (8, 1, 20, 19.99, 399.80, 0.00, '2025-10-18 09:45:00', 'credit_card', 'completed'),
    (9, 2, 8, 12.99, 103.92, 5.00, '2025-10-20 14:15:00', 'paypal', 'completed'),
    (10, 3, 15, 8.99, 134.85, 10.00, '2025-10-22 10:20:00', 'credit_card', 'completed'),
    (3, 4, 2, 249.99, 499.98, 50.00, '2025-10-25 16:30:00', 'credit_card', 'completed'),
    (4, 5, 1, 599.99, 599.99, 0.00, '2025-10-26 11:45:00', 'debit_card', 'completed'),
    (1, 7, 3, 1299.99, 3899.97, 200.00, '2025-10-28 08:30:00', 'credit_card', 'completed'),
    (5, 8, 2, 89.99, 179.98, 0.00, '2025-10-29 09:15:00', 'paypal', 'pending'),
    (6, 9, 1, 79.99, 79.99, 0.00, '2025-10-29 10:00:00', 'credit_card', 'completed'),
    (2, 10, 3, 29.99, 89.97, 0.00, '2025-10-29 11:30:00', 'debit_card', 'completed')
ON CONFLICT DO NOTHING;

-- Insert product reviews
INSERT INTO product_reviews (product_id, user_id, rating, review_text, helpful_count, created_at) VALUES
    (1, 2, 5, 'Excellent laptop! Fast and reliable for work.', 15, '2025-08-25 10:00:00'),
    (1, 3, 4, 'Good performance but a bit pricey.', 8, '2025-09-10 14:30:00'),
    (2, 1, 5, 'Perfect wireless mouse, very responsive.', 12, '2025-09-01 09:15:00'),
    (3, 4, 5, 'Most comfortable office chair I have owned!', 20, '2025-09-20 11:45:00'),
    (4, 5, 4, 'Great desk but assembly took some time.', 6, '2025-10-05 15:20:00'),
    (5, 1, 3, 'Coffee maker works but quality could be better.', 4, '2025-10-10 08:30:00'),
    (6, 7, 5, 'Amazing sound quality for the price!', 18, '2025-10-12 16:00:00'),
    (7, 8, 4, 'Good lamp with adjustable brightness.', 7, '2025-10-15 12:15:00'),
    (1, 9, 5, 'Best laptop for development work!', 22, '2025-10-20 10:45:00'),
    (2, 10, 4, 'Solid mouse, good battery life.', 9, '2025-10-22 14:00:00')
ON CONFLICT DO NOTHING;

-- Insert inventory movements
INSERT INTO inventory_movements (product_id, movement_type, quantity, reference_number, notes, movement_date) VALUES
    (1, 'in', 100, 'PO-2025-001', 'Initial stock purchase', '2025-08-01 09:00:00'),
    (2, 'in', 500, 'PO-2025-002', 'Bulk order of mice', '2025-08-01 09:00:00'),
    (1, 'out', 6, 'SO-2025-001', 'Sales transaction', '2025-08-15 10:30:00'),
    (2, 'out', 18, 'SO-2025-002', 'Multiple sales', '2025-08-20 14:20:00'),
    (3, 'in', 150, 'PO-2025-003', 'Chair restocking', '2025-09-01 10:00:00'),
    (4, 'in', 80, 'PO-2025-004', 'Desk inventory', '2025-09-01 10:00:00'),
    (3, 'out', 3, 'SO-2025-003', 'Sales transactions', '2025-10-25 16:30:00'),
    (1, 'adjustment', -2, 'ADJ-2025-001', 'Damaged units', '2025-10-28 15:00:00'),
    (5, 'in', 200, 'PO-2025-005', 'Coffee maker stock', '2025-09-15 11:00:00'),
    (6, 'in', 300, 'PO-2025-006', 'Speaker inventory', '2025-10-01 09:30:00')
ON CONFLICT DO NOTHING;

-- Insert customer analytics (time-series data for the last 30 days)
INSERT INTO customer_analytics (user_id, metric_name, metric_value, recorded_date) VALUES
    -- User 1 metrics
    (1, 'total_spent', 2599.98, '2025-10-01'),
    (1, 'orders_count', 2, '2025-10-01'),
    (1, 'avg_order_value', 1299.99, '2025-10-01'),
    (1, 'total_spent', 2999.78, '2025-10-15'),
    (1, 'orders_count', 3, '2025-10-15'),
    -- User 2 metrics
    (2, 'total_spent', 149.95, '2025-10-01'),
    (2, 'orders_count', 1, '2025-10-01'),
    (2, 'total_spent', 253.87, '2025-10-20'),
    (2, 'orders_count', 2, '2025-10-20'),
    -- User 3 metrics
    (3, 'total_spent', 249.99, '2025-10-01'),
    (3, 'orders_count', 1, '2025-10-01'),
    (3, 'total_spent', 884.84, '2025-10-22'),
    (3, 'orders_count', 3, '2025-10-22'),
    -- Revenue metrics per product category
    (NULL, 'category_revenue_computers', 11299.92, '2025-10-29'),
    (NULL, 'category_revenue_accessories', 1079.64, '2025-10-29'),
    (NULL, 'category_revenue_furniture', 2409.94, '2025-10-29'),
    (NULL, 'monthly_revenue', 15789.50, '2025-10-29'),
    (NULL, 'monthly_orders', 18, '2025-10-29')
ON CONFLICT DO NOTHING;

-- Create a view for complex queries
CREATE OR REPLACE VIEW sales_summary AS
SELECT
    p.name AS product_name,
    p.category,
    COUNT(st.id) AS total_sales,
    SUM(st.quantity) AS total_quantity_sold,
    SUM(st.total_amount) AS total_revenue,
    AVG(st.total_amount) AS avg_transaction_value,
    SUM(st.discount_amount) AS total_discounts
FROM products p
LEFT JOIN sales_transactions st ON p.id = st.product_id
WHERE st.status = 'completed'
GROUP BY p.id, p.name, p.category
ORDER BY total_revenue DESC;

-- Create view for employee department summary
CREATE OR REPLACE VIEW department_summary AS
SELECT
    d.name AS department_name,
    d.location,
    d.budget,
    COUNT(e.id) AS employee_count,
    AVG(e.salary) AS avg_salary,
    SUM(e.salary) AS total_salaries,
    MAX(e.salary) AS highest_salary,
    MIN(e.salary) AS lowest_salary
FROM departments d
LEFT JOIN employees e ON d.id = e.department_id
WHERE e.is_active = true
GROUP BY d.id, d.name, d.location, d.budget
ORDER BY total_salaries DESC;

-- Create view for top customers
CREATE OR REPLACE VIEW top_customers AS
SELECT
    u.id,
    u.name,
    u.email,
    u.city,
    COUNT(DISTINCT st.id) AS total_orders,
    SUM(st.quantity) AS total_items_purchased,
    SUM(st.total_amount) AS total_spent,
    AVG(st.total_amount) AS avg_order_value,
    MAX(st.sale_date) AS last_purchase_date
FROM users u
LEFT JOIN sales_transactions st ON u.id = st.user_id
WHERE st.status = 'completed'
GROUP BY u.id, u.name, u.email, u.city
ORDER BY total_spent DESC;
