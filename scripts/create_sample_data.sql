-- Create sample users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    city VARCHAR(50),
    age INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT INTO users (name, email, city, age) VALUES
    ('John Doe', 'john@example.com', 'New York', 28),
    ('Jane Smith', 'jane@example.com', 'Los Angeles', 34),
    ('Bob Johnson', 'bob@example.com', 'Chicago', 45),
    ('Alice Williams', 'alice@example.com', 'Houston', 29),
    ('Charlie Brown', 'charlie@example.com', 'Phoenix', 31),
    ('Diana Prince', 'diana@example.com', 'Philadelphia', 26),
    ('Eve Davis', 'eve@example.com', 'San Antonio', 38),
    ('Frank Miller', 'frank@example.com', 'San Diego', 42),
    ('Grace Lee', 'grace@example.com', 'Dallas', 33),
    ('Henry Wilson', 'henry@example.com', 'San Jose', 27)
ON CONFLICT (email) DO NOTHING;

-- Create sample products table
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    price DECIMAL(10, 2),
    stock INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample products
INSERT INTO products (name, category, price, stock) VALUES
    ('Laptop Pro', 'Electronics', 1299.99, 50),
    ('Wireless Mouse', 'Electronics', 29.99, 200),
    ('Office Chair', 'Furniture', 249.99, 75),
    ('Standing Desk', 'Furniture', 599.99, 30),
    ('Coffee Maker', 'Appliances', 89.99, 100),
    ('Bluetooth Speaker', 'Electronics', 79.99, 150),
    ('Desk Lamp', 'Furniture', 39.99, 120),
    ('USB-C Cable', 'Electronics', 19.99, 300),
    ('Notebook Set', 'Stationery', 12.99, 250),
    ('Pen Set', 'Stationery', 8.99, 400)
ON CONFLICT DO NOTHING;

-- Create sample orders table
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    total_amount DECIMAL(10, 2),
    status VARCHAR(20),
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample orders
INSERT INTO orders (user_id, total_amount, status, order_date) VALUES
    (1, 1329.98, 'delivered', '2025-10-15 10:30:00'),
    (2, 89.99, 'pending', '2025-10-28 14:20:00'),
    (3, 849.98, 'delivered', '2025-10-20 09:15:00'),
    (4, 29.99, 'shipped', '2025-10-27 16:45:00'),
    (5, 259.97, 'delivered', '2025-10-18 11:30:00'),
    (1, 79.99, 'pending', '2025-10-29 08:00:00'),
    (6, 599.99, 'delivered', '2025-10-22 13:20:00'),
    (7, 129.97, 'shipped', '2025-10-26 15:10:00'),
    (8, 1299.99, 'pending', '2025-10-29 10:05:00'),
    (9, 49.98, 'delivered', '2025-10-25 12:30:00')
ON CONFLICT DO NOTHING;
