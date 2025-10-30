#!/usr/bin/env python3
"""
Seed script for populating the database with sample data.

Usage:
    python scripts/seed_sample_data.py

This script will:
1. Insert sample users, products, and orders
2. Insert departments and employees
3. Insert sales transactions
4. Insert product reviews
5. Insert inventory movements
6. Insert customer analytics data
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from src.config import settings
from datetime import datetime, date

def seed_database():
    """Seed the database with sample data"""

    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        print("🌱 Starting database seeding...")

        # Insert users
        print("\n📝 Inserting users...")
        session.execute(text("""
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
        """))
        print("✅ Users inserted")

        # Insert products
        print("\n📝 Inserting products...")
        session.execute(text("""
            INSERT INTO products (name, category, price, stock) VALUES
                ('Laptop Pro', 'Computers', 1299.99, 50),
                ('Wireless Mouse', 'Accessories', 29.99, 200),
                ('Office Chair', 'Office Furniture', 249.99, 75),
                ('Standing Desk', 'Office Furniture', 599.99, 30),
                ('Coffee Maker', 'Kitchen', 89.99, 100),
                ('Bluetooth Speaker', 'Accessories', 79.99, 150),
                ('Desk Lamp', 'Office Furniture', 39.99, 120),
                ('USB-C Cable', 'Accessories', 19.99, 300),
                ('Notebook Set', 'Stationery', 12.99, 250),
                ('Pen Set', 'Stationery', 8.99, 400)
            ON CONFLICT DO NOTHING;
        """))
        print("✅ Products inserted")

        # Insert departments
        print("\n📝 Inserting departments...")
        session.execute(text("""
            INSERT INTO departments (name, budget, location) VALUES
                ('Engineering', 2500000.00, 'San Francisco'),
                ('Sales', 1800000.00, 'New York'),
                ('Marketing', 1200000.00, 'Los Angeles'),
                ('Finance', 1500000.00, 'Chicago'),
                ('Human Resources', 800000.00, 'Boston'),
                ('Operations', 1000000.00, 'Seattle')
            ON CONFLICT DO NOTHING;
        """))
        print("✅ Departments inserted")

        # Insert employees
        print("\n📝 Inserting employees...")
        session.execute(text("""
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
        """))
        print("✅ Employees inserted")

        # Insert orders
        print("\n📝 Inserting orders...")
        session.execute(text("""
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
        """))
        print("✅ Orders inserted")

        # Insert categories
        print("\n📝 Inserting categories...")
        session.execute(text("""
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
        """))
        print("✅ Categories inserted")

        # Insert sales transactions
        print("\n📝 Inserting sales transactions...")
        session.execute(text("""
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
        """))
        print("✅ Sales transactions inserted")

        # Insert product reviews
        print("\n📝 Inserting product reviews...")
        session.execute(text("""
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
        """))
        print("✅ Product reviews inserted")

        # Insert inventory movements
        print("\n📝 Inserting inventory movements...")
        session.execute(text("""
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
        """))
        print("✅ Inventory movements inserted")

        # Insert customer analytics
        print("\n📝 Inserting customer analytics...")
        session.execute(text("""
            INSERT INTO customer_analytics (user_id, metric_name, metric_value, recorded_date) VALUES
                (1, 'total_spent', 2599.98, '2025-10-01'),
                (1, 'orders_count', 2, '2025-10-01'),
                (1, 'avg_order_value', 1299.99, '2025-10-01'),
                (1, 'total_spent', 2999.78, '2025-10-15'),
                (1, 'orders_count', 3, '2025-10-15'),
                (2, 'total_spent', 149.95, '2025-10-01'),
                (2, 'orders_count', 1, '2025-10-01'),
                (2, 'total_spent', 253.87, '2025-10-20'),
                (2, 'orders_count', 2, '2025-10-20'),
                (3, 'total_spent', 249.99, '2025-10-01'),
                (3, 'orders_count', 1, '2025-10-01'),
                (3, 'total_spent', 884.84, '2025-10-22'),
                (3, 'orders_count', 3, '2025-10-22'),
                (NULL, 'category_revenue_computers', 11299.92, '2025-10-29'),
                (NULL, 'category_revenue_accessories', 1079.64, '2025-10-29'),
                (NULL, 'category_revenue_furniture', 2409.94, '2025-10-29'),
                (NULL, 'monthly_revenue', 15789.50, '2025-10-29'),
                (NULL, 'monthly_orders', 18, '2025-10-29')
            ON CONFLICT DO NOTHING;
        """))
        print("✅ Customer analytics inserted")

        # Commit all changes
        session.commit()

        # Print summary
        print("\n" + "="*50)
        print("✅ Database seeding completed successfully!")
        print("="*50)

        # Count records
        result = session.execute(text("SELECT COUNT(*) FROM users"))
        print(f"📊 Users: {result.scalar()}")

        result = session.execute(text("SELECT COUNT(*) FROM products"))
        print(f"📊 Products: {result.scalar()}")

        result = session.execute(text("SELECT COUNT(*) FROM departments"))
        print(f"📊 Departments: {result.scalar()}")

        result = session.execute(text("SELECT COUNT(*) FROM employees"))
        print(f"📊 Employees: {result.scalar()}")

        result = session.execute(text("SELECT COUNT(*) FROM orders"))
        print(f"📊 Orders: {result.scalar()}")

        result = session.execute(text("SELECT COUNT(*) FROM sales_transactions"))
        print(f"📊 Sales Transactions: {result.scalar()}")

        result = session.execute(text("SELECT COUNT(*) FROM product_reviews"))
        print(f"📊 Product Reviews: {result.scalar()}")

        print("\n🎉 Sample data is ready to use!")

    except Exception as e:
        session.rollback()
        print(f"\n❌ Error seeding database: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_database()
