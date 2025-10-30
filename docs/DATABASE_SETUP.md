# Database Setup Guide

This guide explains how to set up the database schema and seed it with sample data.

## Prerequisites

- PostgreSQL 12+ installed and running
- Python 3.8+ with virtual environment
- Access to create databases

## Quick Setup

### Option 1: Using Alembic Migrations (Recommended)

```bash
# 1. Activate virtual environment
source venv/bin/activate

# 2. Set up your database URL in .env
cp .env.example .env
nano .env  # Edit DATABASE_URL

# 3. Run migrations to create schema
alembic upgrade head

# 4. Seed with sample data (optional)
python scripts/seed_sample_data.py
```

### Option 2: Using SQL Scripts Directly

```bash
# 1. Create database
createdb querybot  # or your preferred database name

# 2. Run SQL scripts in order
psql -d querybot -f scripts/create_sample_data.sql
psql -d querybot -f scripts/create_complex_data.sql
```

---

## Detailed Setup Instructions

### Step 1: Create PostgreSQL Database

```bash
# Create a new database
createdb querybot

# Or connect to PostgreSQL and create it
psql -U postgres
CREATE DATABASE querybot;
\q
```

### Step 2: Configure Environment

Create a `.env` file with your database connection:

```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost/querybot

# AI Configuration
AI_PROVIDER=groq
GROQ_API_KEY=your-groq-api-key

# Application Configuration
SECRET_KEY=your-secret-key
DEBUG=True
```

### Step 3: Run Migrations

Alembic migrations will create all the necessary tables:

```bash
# Make sure you're in the project root
cd /path/to/query-bot-ai

# Activate virtual environment
source venv/bin/activate

# Run all migrations
alembic upgrade head
```

This will create the following tables:
- `queries` - Query history (migration 001)
- `analytics_results` - Analytics results (migration 001)
- `users` - Customer data (migration 002)
- `products` - Product catalog (migration 002)
- `orders` - Order history (migration 002)
- `departments` - Company departments (migration 002)
- `employees` - Employee records (migration 002)
- `categories` - Product categories (migration 002)
- `sales_transactions` - Sales data (migration 002)
- `product_reviews` - Customer reviews (migration 002)
- `inventory_movements` - Stock movements (migration 002)
- `customer_analytics` - Analytics metrics (migration 002)

And these views:
- `sales_summary` - Sales metrics by product
- `department_summary` - Department statistics
- `top_customers` - Customer spending analysis

### Step 4: Seed Sample Data (Optional)

To populate the database with sample data for testing:

```bash
python scripts/seed_sample_data.py
```

This will insert:
- 10 users
- 10 products
- 10 orders
- 6 departments
- 15 employees
- 10 product categories
- 18 sales transactions
- 10 product reviews
- 10 inventory movements
- 18 customer analytics records

---

## Migration Management

### Check Migration Status

```bash
# Show current revision
alembic current

# Show migration history
alembic history
```

### Create New Migration

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "description of changes"

# Create empty migration template
alembic revision -m "description of changes"
```

### Rollback Migrations

```bash
# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade <revision_id>

# Rollback all migrations
alembic downgrade base
```

---

## Database Schema Overview

### Core Tables

**queries**
- Stores natural language queries and generated SQL
- Used by the main query endpoint

**analytics_results**
- Stores analytics computation results
- Linked to queries via `query_id`

### Sample Data Tables

**users**
- Customer information (name, email, city, age)
- Referenced by orders and sales transactions

**products**
- Product catalog (name, category, price, stock)
- Referenced by orders, sales, reviews

**departments**
- Company departments (name, budget, location)
- Referenced by employees

**employees**
- Employee records (name, salary, position, department)
- Linked to departments via `department_id`

**sales_transactions**
- Detailed sales records with pricing and discounts
- Links products and users

**product_reviews**
- Customer reviews with ratings (1-5)
- Links products and users

**inventory_movements**
- Stock movements (in/out/adjustments)
- Tracks product inventory changes

**customer_analytics**
- Time-series metrics for business intelligence
- User spending patterns and platform metrics

### Views

**sales_summary**
```sql
-- Pre-computed sales metrics by product
SELECT * FROM sales_summary;
```

**department_summary**
```sql
-- Department statistics including employee count and salaries
SELECT * FROM department_summary;
```

**top_customers**
```sql
-- Customer ranking by total spending
SELECT * FROM top_customers;
```

---

## Verification

### Verify Tables Created

```bash
# Using psql
psql -d querybot -c "\dt"

# Or using Python
python -c "
from sqlalchemy import create_engine, inspect
engine = create_engine('postgresql://user:pass@localhost/querybot')
inspector = inspect(engine)
tables = inspector.get_table_names()
print('Tables:', tables)
"
```

### Verify Data Loaded

```bash
# Count records in each table
psql -d querybot -c "
SELECT
  'users' as table_name, COUNT(*) as count FROM users
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'employees', COUNT(*) FROM employees
UNION ALL
SELECT 'sales_transactions', COUNT(*) FROM sales_transactions;
"
```

### Test a Query

```bash
# Test the API with a sample query
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me all users"}'
```

---

## Troubleshooting

### Migration Errors

**Error: "Can't locate revision identified by 'xxxxx'"**
```bash
# Reset alembic version
alembic stamp head
```

**Error: "Target database is not up to date"**
```bash
# Check current version
alembic current

# Upgrade to latest
alembic upgrade head
```

### Connection Errors

**Error: "could not connect to server"**
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Start if needed
sudo systemctl start postgresql
```

**Error: "database 'querybot' does not exist"**
```bash
# Create the database
createdb querybot
```

### Permission Errors

**Error: "permission denied for schema public"**
```sql
-- Grant permissions
GRANT ALL ON SCHEMA public TO your_username;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO your_username;
```

---

## Production Considerations

### Before Deploying

1. **Backup Strategy**
   ```bash
   # Create backup
   pg_dump querybot > backup_$(date +%Y%m%d).sql

   # Restore backup
   psql querybot < backup_20251029.sql
   ```

2. **Security**
   - Use strong passwords
   - Limit database user permissions
   - Use SSL connections for remote databases
   - Never commit `.env` file with real credentials

3. **Performance**
   ```sql
   -- Add indexes for frequently queried columns
   CREATE INDEX idx_users_email ON users(email);
   CREATE INDEX idx_sales_user_id ON sales_transactions(user_id);
   CREATE INDEX idx_sales_product_id ON sales_transactions(product_id);
   CREATE INDEX idx_sales_date ON sales_transactions(sale_date);
   ```

4. **Monitoring**
   ```sql
   -- Check table sizes
   SELECT
     schemaname,
     tablename,
     pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
   FROM pg_tables
   WHERE schemaname = 'public'
   ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
   ```

---

## Additional Resources

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)

---

## Support

If you encounter issues:
1. Check the logs in `app.log`
2. Verify your `.env` configuration
3. Ensure PostgreSQL is running
4. Check migration status with `alembic current`
5. Review error messages carefully

For complex query examples, see `COMPLEX_QUERY_EXAMPLES.md`.
