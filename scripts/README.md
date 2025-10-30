# Scripts Directory

This directory contains bash scripts for managing the database, RAG (vector database), and system health monitoring.

## 📋 Available Scripts

## Database Management

### 1. `setup_database.sh` - Complete Database Setup

**Purpose:** Automated database setup with migrations and optional data seeding.

**Usage:**
```bash
./scripts/setup_database.sh
```

**What it does:**
- ✅ Loads environment variables from `.env`
- ✅ Checks PostgreSQL is running
- ✅ Creates database if it doesn't exist
- ✅ Sets up virtual environment if needed
- ✅ Runs Alembic migrations
- ✅ Optionally seeds sample data
- ✅ Verifies database setup

**Requirements:**
- `.env` file configured
- PostgreSQL running
- `python3-venv` installed

---

### 2. `seed_data.sh` - Seed Sample Data

**Purpose:** Quickly populate database with sample data using native PostgreSQL.

**Usage:**
```bash
./scripts/seed_data.sh
```

**What it does:**
- ✅ Inserts 10 users
- ✅ Inserts 10 products
- ✅ Inserts 6 departments
- ✅ Inserts 15 employees
- ✅ Inserts 10 orders
- ✅ Inserts 18 sales transactions
- ✅ Inserts 10 product reviews
- ✅ Inserts 10 inventory movements
- ✅ Inserts 18 customer analytics records
- ✅ Shows summary of records created

**Features:**
- Fast bulk insertion using psql
- Handles conflicts gracefully with `ON CONFLICT DO NOTHING`
- No Python dependencies required
- Can be run multiple times safely

---

### 3. `reset_database.sh` - Reset Database

**Purpose:** Drop all tables and recreate from scratch.

**⚠️ WARNING:** This will DELETE ALL DATA!

**Usage:**
```bash
./scripts/reset_database.sh
```

**What it does:**
- ⚠️  Asks for confirmation (must type 'YES')
- ⚠️  Drops all views
- ⚠️  Drops all tables
- ⚠️  Drops alembic version table
- ✅ Runs migrations from scratch
- ✅ Optionally seeds data

**Use cases:**
- Fresh start during development
- Testing migrations
- Cleaning up corrupted data

---

## RAG Management

### 4. `setup_qdrant.sh` - Setup Qdrant Vector Database

**Purpose:** Setup Qdrant for RAG (Retrieval-Augmented Generation) features.

**Usage:**
```bash
./scripts/setup_qdrant.sh
```

**Options:**
1. Docker container (recommended) - Automatically sets up Qdrant in Docker
2. Use existing Qdrant service - Connect to existing Qdrant instance
3. Skip Qdrant setup - Use in-memory mode (RAG disabled)

**What it does:**
- ✅ Creates Qdrant Docker container (if using Docker option)
- ✅ Configures Qdrant URL in `.env`
- ✅ Tests connectivity
- ✅ Provides access to Qdrant Web UI

**Requirements:**
- Docker installed (for option 1)
- `.env` file (will be created/updated)

---

### 5. `initialize_rag.sh` - Initialize RAG Collections

**Purpose:** Initialize Qdrant collections and seed with common query examples.

**Usage:**
```bash
./scripts/initialize_rag.sh
```

**What it does:**
- ✅ Creates `db_schema` collection for database schemas
- ✅ Creates `query_examples` collection for query learning
- ✅ Seeds 10 common query patterns
- ✅ Validates Qdrant connectivity

**Requirements:**
- Qdrant running (run `setup_qdrant.sh` first)
- Virtual environment with dependencies installed

**Features:**
- Common query examples for:
  - User queries
  - Order management
  - Sales analytics
  - Product reviews
  - Employee data

---

## System Monitoring

### 6. `health_check.sh` - Comprehensive System Health Check

**Purpose:** Monitor all system components and verify operational status.

**Usage:**
```bash
./scripts/health_check.sh
```

**What it checks:**
- ✅ PostgreSQL database connectivity and status
- ✅ Qdrant vector database (if configured)
- ✅ FastAPI application health
- ✅ RAG service status and statistics
- ✅ System resources (disk, memory)
- ✅ Running processes

**Exit Codes:**
- `0` - All systems healthy
- `1` - System operational with warnings (degraded)
- `2` - System unhealthy (requires attention)

**Output:**
- Color-coded status messages
- Detailed component information
- Resource utilization stats
- Next steps recommendations

---

## 🚀 Quick Start for New Users

### First Time Setup

```bash
# 1. Copy environment file
cp .env.example .env
nano .env  # Edit with your settings

# 2. Run complete database setup
./scripts/setup_database.sh

# 3. (Optional) Setup RAG for enhanced query accuracy
./scripts/setup_qdrant.sh
./scripts/initialize_rag.sh

# 4. Check system health
./scripts/health_check.sh

# That's it! System is ready.
```

### Subsequent Setups

```bash
# If database already exists but you want fresh data
./scripts/reset_database.sh

# If you just need to add/refresh sample data
./scripts/seed_data.sh
```

---

## 📝 Script Details

### Environment Variables Required

All scripts read from `.env`:

```env
DATABASE_URL=postgresql://username:password@host:port/database
```

The scripts automatically parse this URL to extract:
- `DB_USER` - Database username
- `DB_PASS` - Database password
- `DB_HOST` - Database host
- `DB_PORT` - Database port
- `DB_NAME` - Database name

### Color-Coded Output

Scripts use colored output for clarity:
- 🔵 **Blue**: Information messages
- 🟢 **Green**: Success messages
- 🟡 **Yellow**: Warnings
- 🔴 **Red**: Errors

### Error Handling

All scripts use `set -e` to exit on errors, ensuring:
- Database operations don't continue after failures
- Clear error messages are displayed
- No partial setups

---

## 🔧 Troubleshooting

### "Permission denied"

```bash
# Make scripts executable
chmod +x scripts/*.sh
```

### "PostgreSQL not running"

```bash
# Start PostgreSQL
sudo systemctl start postgresql

# Check status
sudo systemctl status postgresql
```

### "Database already exists" during setup

```bash
# Either:
# 1. Use reset script to recreate
./scripts/reset_database.sh

# 2. Or drop manually
dropdb your_database_name
```

### "No such file or directory: .env"

```bash
# Create .env from example
cp .env.example .env
nano .env  # Configure your settings
```

### "Connection refused"

Check your `.env` file:
- Verify `DATABASE_URL` is correct
- Ensure PostgreSQL is running
- Test connection: `psql -h host -p port -U user -d database`

---

## 📊 Sample Data Overview

The seed scripts create a realistic e-commerce/company database:

**Users & Orders:**
- 10 customers in various US cities
- 10 orders with different statuses (delivered, pending, shipped)

**Products:**
- 10 products across categories (Computers, Accessories, Furniture, etc.)
- Realistic pricing and stock levels

**Company Data:**
- 6 departments (Engineering, Sales, Marketing, Finance, HR, Operations)
- 15 employees with salaries ranging from $78k-$165k
- Department budgets and locations

**Sales Data:**
- 18 completed sales transactions (last 3 months)
- Various payment methods (credit card, PayPal, debit card)
- Discounts and pricing

**Reviews & Analytics:**
- 10 product reviews with ratings 1-5
- Customer analytics metrics
- Inventory movement history

---

## 🎯 Common Workflows

### Development Workflow

```bash
# Start fresh each day
./scripts/reset_database.sh

# Make schema changes
nano alembic/versions/xxx_my_changes.py

# Apply changes
source venv/bin/activate
alembic upgrade head

# Test with fresh data
./scripts/seed_data.sh
```

### Testing Workflow

```bash
# Reset for each test run
./scripts/reset_database.sh

# Run tests
pytest
```

### CI/CD Workflow

```bash
# In CI pipeline
export DATABASE_URL="postgresql://ci:password@localhost/ci_db"
./scripts/setup_database.sh
# Run tests
# Cleanup happens automatically
```

---

## 📚 Additional Resources

- **Alembic Docs:** https://alembic.sqlalchemy.org/
- **PostgreSQL Docs:** https://www.postgresql.org/docs/
- **Main Setup Guide:** See `DATABASE_SETUP.md` in project root
- **Query Examples:** See `COMPLEX_QUERY_EXAMPLES.md`

---

## 🤝 Contributing

When adding new scripts:
1. Use bash for database operations
2. Add error handling with `set -e`
3. Use color-coded output
4. Add confirmation for destructive operations
5. Update this README
6. Make script executable: `chmod +x script_name.sh`

---

## 📝 Notes

- Scripts are idempotent where possible (can be run multiple times)
- Use `ON CONFLICT DO NOTHING` for seed data to allow re-running
- Always backup production data before running reset scripts
- Test scripts in development environment first
