#!/bin/bash
# Reset Database Script
# WARNING: This will DROP ALL DATA and recreate the database from scratch

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }

# Warning banner
echo -e "${RED}╔════════════════════════════════════════════════╗${NC}"
echo -e "${RED}║                  WARNING!                      ║${NC}"
echo -e "${RED}║  This will DELETE ALL DATA in your database!  ║${NC}"
echo -e "${RED}╚════════════════════════════════════════════════╝${NC}"
echo ""

# Load environment
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
else
    print_error ".env file not found!"
    exit 1
fi

# Parse DATABASE_URL
DB_URL="${DATABASE_URL#postgresql://}"
DB_USER=$(echo $DB_URL | cut -d':' -f1)
DB_TEMP=$(echo $DB_URL | cut -d':' -f2-)
DB_PASS=$(echo $DB_TEMP | cut -d'@' -f1)
DB_HOST_PORT=$(echo $DB_TEMP | cut -d'@' -f2)
DB_HOST=$(echo $DB_HOST_PORT | cut -d':' -f1)
DB_PORT_DB=$(echo $DB_HOST_PORT | cut -d':' -f2)
DB_PORT=$(echo $DB_PORT_DB | cut -d'/' -f1)
DB_NAME=$(echo $DB_PORT_DB | cut -d'/' -f2)

export PGPASSWORD="$DB_PASS"

print_warning "Database: $DB_NAME on $DB_HOST:$DB_PORT"
echo ""

# Confirmation
read -p "Are you ABSOLUTELY SURE you want to reset the database? Type 'YES' to continue: " confirmation

if [ "$confirmation" != "YES" ]; then
    print_info "Reset cancelled"
    exit 0
fi

echo ""
print_info "Starting database reset..."

# Drop all tables and views
print_info "Dropping all tables and views..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" << 'EOF'
-- Drop views first
DROP VIEW IF EXISTS top_customers CASCADE;
DROP VIEW IF EXISTS department_summary CASCADE;
DROP VIEW IF EXISTS sales_summary CASCADE;

-- Drop tables in correct order (respecting foreign keys)
DROP TABLE IF EXISTS customer_analytics CASCADE;
DROP TABLE IF EXISTS inventory_movements CASCADE;
DROP TABLE IF EXISTS product_reviews CASCADE;
DROP TABLE IF EXISTS sales_transactions CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS departments CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS analytics_results CASCADE;
DROP TABLE IF EXISTS queries CASCADE;

-- Drop alembic version table
DROP TABLE IF EXISTS alembic_version CASCADE;

\echo ''
\echo 'All tables and views dropped'
EOF

print_success "Database cleared"

# Reset alembic
print_info "Resetting alembic migrations..."
if [ -d "venv" ]; then
    source venv/bin/activate

    # Run migrations
    print_info "Running migrations..."
    alembic upgrade head
    print_success "Migrations completed"

    # Seed data option
    read -p "Do you want to seed with sample data? (y/N): " -n 1 -r
    echo

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Seeding data..."
        ./scripts/seed_data.sh
    fi
else
    print_warning "Virtual environment not found. Run migrations manually:"
    print_info "  source venv/bin/activate"
    print_info "  alembic upgrade head"
fi

# Show final state
print_info "Database state:"
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" << 'EOF'
\dt
EOF

echo ""
print_success "Database reset complete!"
