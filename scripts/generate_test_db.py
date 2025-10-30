#!/usr/bin/env python3
"""
Generate comprehensive test database for the Agentic AI Query Platform

This script creates a SQLite test database with realistic sample data
that can be used to test all platform functionality including:
- Natural language query processing
- Analytics and visualization
- Error handling
- Rate limiting
- Authentication
"""

import sqlite3
import random
import datetime
import json
from pathlib import Path

def generate_test_database(db_path: str = "test_database.db"):
    """Generate comprehensive test database with sample data"""
    
    # Remove existing database if it exists
    if Path(db_path).exists():
        Path(db_path).unlink()
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("🗄️ Generating comprehensive test database...")
    
    # Create tables
    create_tables(cursor)
    
    # Generate sample data
    customers = generate_customers(cursor, count=50)
    products = generate_products(cursor, count=100)
    orders = generate_orders(cursor, customers, products, count=200)
    order_items = generate_order_items(cursor, orders, products, count=500)
    employees = generate_employees(cursor, count=25)
    departments = generate_departments(cursor, count=8)
    sales_data = generate_sales_data(cursor, employees, count=365)
    
    conn.commit()
    
    print(f"✅ Test database generated successfully: {db_path}")
    print(f"📊 Database summary:")
    print(f"   - Customers: {len(customers)}")
    print(f"   - Products: {len(products)}")
    print(f"   - Orders: {len(orders)}")
    print(f"   - Order Items: {len(order_items)}")
    print(f"   - Employees: {len(employees)}")
    print(f"   - Departments: {len(departments)}")
    print(f"   - Sales Records: {len(sales_data)}")
    
    conn.close()
    return db_path

def create_tables(cursor):
    """Create all necessary tables"""
    
    # Customers table
    cursor.execute("""
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            city TEXT,
            country TEXT,
            registration_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_orders INTEGER DEFAULT 0,
            total_spent DECIMAL(10,2) DEFAULT 0
        )
    """)
    
    # Products table
    cursor.execute("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT,
            price DECIMAL(10,2) NOT NULL,
            stock_quantity INTEGER DEFAULT 0,
            supplier TEXT,
            created_date DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Orders table
    cursor.execute("""
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_amount DECIMAL(10,2) DEFAULT 0,
            status TEXT DEFAULT 'pending',
            shipping_address TEXT,
            payment_method TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)
    
    # Order Items table
    cursor.execute("""
        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price DECIMAL(10,2) NOT NULL,
            total_price DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)
    
    # Employees table
    cursor.execute("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE,
            department TEXT,
            position TEXT,
            hire_date DATETIME,
            salary DECIMAL(10,2),
            performance_score DECIMAL(3,2)
        )
    """)
    
    # Departments table
    cursor.execute("""
        CREATE TABLE departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            budget DECIMAL(12,2),
            location TEXT,
            manager_id INTEGER,
            created_date DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Sales data table
    cursor.execute("""
        CREATE TABLE sales_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            sale_date DATE,
            product_category TEXT,
            revenue DECIMAL(10,2),
            quantity_sold INTEGER,
            region TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(id)
        )
    """)
    
    # Analytics test table
    cursor.execute("""
        CREATE TABLE analytics_test (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            value DECIMAL(10,2),
            date_recorded DATE,
            metadata TEXT
        )
    """)

def generate_customers(cursor, count=50):
    """Generate sample customers"""
    
    first_names = [
        "John", "Jane", "Michael", "Sarah", "David", "Emily", "Chris", "Lisa",
        "Tom", "Anna", "James", "Emma", "Robert", "Olivia", "William", "Sophia",
        "Richard", "Isabella", "Charles", "Mia", "Joseph", "Charlotte", "Daniel", "Amelia",
        "Matthew", "Harper", "Anthony", "Evelyn", "Mark", "Abigail", "Donald", "Emily",
        "Steven", "Elizabeth", "Paul", "Sofia", "Andrew", "Avery", "Joshua", "Ella"
    ]
    
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
        "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
        "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young",
        "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores"
    ]
    
    cities = [
        "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego",
        "Dallas", "San Jose", "Austin", "Jacksonville", "Fort Worth", "Columbus", "San Francisco", "Charlotte",
        "Seattle", "Denver", "El Paso", "Detroit", "Washington", "Boston", "Nashville", "Portland",
        "Oklahoma City", "Las Vegas", "Louisville", "Baltimore", "Milwaukee", "Albuquerque", "Tucson",
        "Fresno", "Sacramento", "Kansas City", "Mesa", "Atlanta", "Omaha", "Colorado Springs", "Raleigh"
    ]
    
    countries = ["USA", "Canada", "UK", "Germany", "France", "Australia", "Japan", "Spain"]
    
    customers = []
    
    for i in range(count):
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        name = f"{first_name} {last_name}"
        email = f"{first_name.lower()}.{last_name.lower()}{i+1}@example.com"
        phone = f"+1{random.randint(1000000000, 9999999999)}"
        city = random.choice(cities)
        country = random.choice(countries)
        
        registration_date = datetime.datetime.now() - datetime.timedelta(days=random.randint(1, 365))
        
        cursor.execute("""
            INSERT INTO customers (name, email, phone, city, country, registration_date)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, phone, city, country, registration_date))
        
        customers.append({
            'id': cursor.lastrowid,
            'name': name,
            'email': email
        })
    
    return customers

def generate_products(cursor, count=100):
    """Generate sample products"""
    
    product_categories = [
        "Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Toys",
        "Automotive", "Health & Beauty", "Food & Beverage", "Office Supplies",
        "Jewelry", "Music", "Software", "Furniture", "Tools"
    ]
    
    product_names = [
        "Smartphone", "Laptop", "Headphones", "Camera", "Tablet", "Smart Watch",
        "T-Shirt", "Jeans", "Sneakers", "Jacket", "Dress", "Hat",
        "Garden Hose", "Plant Pot", "Lawn Mower", "Hedge Trimmer",
        "Basketball", "Tennis Racket", "Golf Club", "Yoga Mat",
        "Fiction Novel", "Cookbook", "Biography", "Comic Book",
        "Action Figure", "Board Game", "Puzzle", "LEGO Set",
        "Car Parts", "Motorcycle Helmet", "Tire", "Battery",
        "Vitamin C", "Shampoo", "Perfume", "Face Cream",
        "Coffee", "Chocolate", "Wine", "Tea", "Spices",
        "Notebook", "Pen Set", "Desk Organizer", "Paper Clips",
        "Gold Ring", "Silver Necklace", "Diamond Earrings", "Watch",
        "Guitar", "Piano", "Drums", "Violin", "Saxophone",
        "Operating System", "Antivirus", "Game", "Productivity Suite",
        "Desk Chair", "Dining Table", "Sofa", "Bookshelf", "Lamp"
    ]
    
    suppliers = [
        "TechCorp", "Global Imports", "Quality Manufacturing", "Premium Supplies",
        "Industrial Co", "Retail Solutions", "Enterprise Products", "Manufacturing Plus"
    ]
    
    products = []
    
    for i in range(count):
        name = f"{random.choice(product_names)} {random.randint(100, 999)}"
        description = f"High quality {name.lower()} with excellent features and durability."
        category = random.choice(product_categories)
        price = round(random.uniform(9.99, 999.99), 2)
        stock_quantity = random.randint(0, 500)
        supplier = random.choice(suppliers)
        created_date = datetime.datetime.now() - datetime.timedelta(days=random.randint(1, 730))
        
        cursor.execute("""
            INSERT INTO products (name, description, category, price, stock_quantity, supplier, created_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, description, category, price, stock_quantity, supplier, created_date))
        
        products.append({
            'id': cursor.lastrowid,
            'name': name,
            'category': category,
            'price': price
        })
    
    return products

def generate_orders(cursor, customers, products, count=200):
    """Generate sample orders"""
    
    order_statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
    payment_methods = ['credit_card', 'debit_card', 'paypal', 'bank_transfer', 'cash']
    shipping_addresses = [
        "123 Main St, New York, NY 10001",
        "456 Oak Ave, Los Angeles, CA 90210",
        "789 Pine Rd, Chicago, IL 60601",
        "321 Elm St, Houston, TX 77001",
        "654 Maple Dr, Phoenix, AZ 85001"
    ]
    
    orders = []
    
    for i in range(count):
        customer = random.choice(customers)
        order_date = datetime.datetime.now() - datetime.timedelta(days=random.randint(1, 180))
        status = random.choice(order_statuses)
        shipping_address = random.choice(shipping_addresses)
        payment_method = random.choice(payment_methods)
        
        # Calculate total amount (will be updated when items are added)
        cursor.execute("""
            INSERT INTO orders (customer_id, order_date, status, shipping_address, payment_method, total_amount)
            VALUES (?, ?, ?, ?, ?, 0)
        """, (customer['id'], order_date, status, shipping_address, payment_method))
        
        orders.append({
            'id': cursor.lastrowid,
            'customer_id': customer['id'],
            'order_date': order_date,
            'status': status
        })
    
    return orders

def generate_order_items(cursor, orders, products, count=500):
    """Generate sample order items"""
    
    order_items = []
    
    for _ in range(count):
        order = random.choice(orders)
        product = random.choice(products)
        quantity = random.randint(1, 5)
        unit_price = product['price']
        total_price = round(quantity * unit_price, 2)
        
        cursor.execute("""
            INSERT INTO order_items (order_id, product_id, quantity, unit_price, total_price)
            VALUES (?, ?, ?, ?, ?)
        """, (order['id'], product['id'], quantity, unit_price, total_price))
        
        # Update order total
        cursor.execute("""
            UPDATE orders 
            SET total_amount = total_amount + ?
            WHERE id = ?
        """, (total_price, order['id']))
        
        order_items.append({
            'order_id': order['id'],
            'product_id': product['id'],
            'quantity': quantity,
            'total_price': total_price
        })
    
    return order_items

def generate_employees(cursor, count=25):
    """Generate sample employees"""
    
    first_names = [
        "Alice", "Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry",
        "Ivy", "Jack", "Kate", "Leo", "Mary", "Nathan", "Olivia", "Paul",
        "Quinn", "Rachel", "Sam", "Tina", "Uma", "Victor", "Wendy", "Xavier", "Yara", "Zoe"
    ]
    
    last_names = [
        "Anderson", "Brown", "Clark", "Davis", "Evans", "Foster", "Green", "Hill",
        "Jackson", "Johnson", "Kim", "Lee", "Miller", "Nelson", "Olsen", "Parker",
        "Quinn", "Roberts", "Smith", "Taylor", "Upton", "Vasquez", "Williams", "Xu", "Young", "Zhang"
    ]
    
    positions = [
        "Software Engineer", "Product Manager", "Data Analyst", "Sales Representative",
        "Marketing Specialist", "HR Manager", "Financial Analyst", "Operations Manager",
        "Customer Service Representative", "Quality Assurance Engineer", "Project Manager",
        "Business Analyst", "Technical Lead", "UI/UX Designer", "DevOps Engineer"
    ]
    
    departments = [
        "Engineering", "Product", "Sales", "Marketing", "Human Resources", "Finance",
        "Operations", "Customer Support", "Quality Assurance", "IT"
    ]
    
    employees = []
    used_emails = set()
    
    for i in range(count):
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        name = f"{first_name} {last_name}"
        
        # Ensure unique email
        base_email = f"{first_name.lower()}.{last_name.lower()}@company.com"
        email = base_email
        counter = 1
        while email in used_emails:
            email = f"{first_name.lower()}.{last_name.lower()}{counter}@company.com"
            counter += 1
        used_emails.add(email)
        
        department = random.choice(departments)
        position = random.choice(positions)
        hire_date = datetime.datetime.now() - datetime.timedelta(days=random.randint(1, 1095))
        salary = round(random.uniform(45000, 150000), 2)
        performance_score = round(random.uniform(3.0, 5.0), 2)
        
        cursor.execute("""
            INSERT INTO employees (first_name, last_name, email, department, position, hire_date, salary, performance_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (first_name, last_name, email, department, position, hire_date, salary, performance_score))
        
        employees.append({
            'id': cursor.lastrowid,
            'department': department,
            'salary': salary
        })
    
    return employees

def generate_departments(cursor, count=8):
    """Generate sample departments"""
    
    department_data = [
        ("Engineering", 500000, "Building A", None),
        ("Sales", 300000, "Building B", None),
        ("Marketing", 200000, "Building B", None),
        ("Human Resources", 150000, "Building C", None),
        ("Finance", 250000, "Building C", None),
        ("Operations", 400000, "Building D", None),
        ("Customer Support", 180000, "Building E", None),
        ("Quality Assurance", 120000, "Building A", None)
    ]
    
    departments = []
    
    for name, budget, location, manager_id in department_data:
        cursor.execute("""
            INSERT INTO departments (name, budget, location, manager_id)
            VALUES (?, ?, ?, ?)
        """, (name, budget, location, manager_id))
        
        departments.append({
            'id': cursor.lastrowid,
            'name': name,
            'budget': budget
        })
    
    return departments

def generate_sales_data(cursor, employees, count=365):
    """Generate daily sales data for the past year"""
    
    categories = ["Electronics", "Clothing", "Home", "Sports", "Books", "Toys"]
    regions = ["North", "South", "East", "West", "Central"]
    
    sales_data = []
    start_date = datetime.date.today() - datetime.timedelta(days=365)
    
    for i in range(count):
        sale_date = start_date + datetime.timedelta(days=i)
        
        # Generate 5-15 sales records per day
        daily_sales = random.randint(5, 15)
        
        for _ in range(daily_sales):
            employee = random.choice(employees) if employees else None
            product_category = random.choice(categories)
            revenue = round(random.uniform(100, 5000), 2)
            quantity_sold = random.randint(1, 50)
            region = random.choice(regions)
            
            cursor.execute("""
                INSERT INTO sales_data (employee_id, sale_date, product_category, revenue, quantity_sold, region)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (employee['id'] if employee else None, sale_date, product_category, revenue, quantity_sold, region))
            
            sales_data.append({
                'employee_id': employee['id'] if employee else None,
                'sale_date': sale_date,
                'product_category': product_category,
                'revenue': revenue
            })
    
    return sales_data

def generate_analytics_test_data(cursor):
    """Generate data specifically for analytics testing"""
    
    categories = ["A", "B", "C", "D", "E"]
    start_date = datetime.date.today() - datetime.timedelta(days=30)
    
    for i in range(100):
        category = random.choice(categories)
        value = round(random.uniform(10, 1000), 2)
        date_recorded = start_date + datetime.timedelta(days=random.randint(0, 29))
        metadata = json.dumps({
            "source": f"test_source_{random.randint(1, 5)}",
            "quality": random.choice(["high", "medium", "low"]),
            "verified": random.choice([True, False])
        })
        
        cursor.execute("""
            INSERT INTO analytics_test (category, value, date_recorded, metadata)
            VALUES (?, ?, ?, ?)
        """, (category, value, date_recorded, metadata))

if __name__ == "__main__":
    db_path = "test_database.db"
    generate_test_database(db_path)
    print(f"\n🎉 Test database generation complete!")
    print(f"📁 Database file: {db_path}")
    print(f"🔧 To use this database, set DATABASE_URL environment variable:")
    print(f"   export DATABASE_URL='sqlite:///{db_path}'")
    print(f"🚀 Run the application: python src/main.py")