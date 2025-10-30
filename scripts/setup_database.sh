#!/bin/bash
# Database Setup Script
# Creates database, runs migrations, and optionally seeds data

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
print_header() {
    echo -e "${BLUE}================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================================${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Load environment variables from .env
load_env() {
    if [ -f .env ]; then
        print_info "Loading environment variables from .env"
        export $(grep -v '^#' .env | xargs)
    else
        print_error ".env file not found!"
        print_info "Please copy .env.example to .env and configure it"
        exit 1
    fi
}

# Parse DATABASE_URL
parse_db_url() {
    # Extract components from DATABASE_URL
    # Format: postgresql://username:password@host:port/database
    DB_URL="${DATABASE_URL}"

    # Remove postgresql:// prefix
    DB_URL="${DB_URL#postgresql://}"

    # Extract username and password
    DB_USER=$(echo $DB_URL | cut -d':' -f1)
    DB_TEMP=$(echo $DB_URL | cut -d':' -f2-)
    DB_PASS=$(echo $DB_TEMP | cut -d'@' -f1)

    # Extract host, port, and database
    DB_HOST_PORT=$(echo $DB_TEMP | cut -d'@' -f2)
    DB_HOST=$(echo $DB_HOST_PORT | cut -d':' -f1)
    DB_PORT_DB=$(echo $DB_HOST_PORT | cut -d':' -f2)
    DB_PORT=$(echo $DB_PORT_DB | cut -d'/' -f1)
    DB_NAME=$(echo $DB_PORT_DB | cut -d'/' -f2)

    print_info "Database: $DB_NAME on $DB_HOST:$DB_PORT"
}

# Check if PostgreSQL is running
check_postgres() {
    print_header "Checking PostgreSQL"

    if command -v pg_isready &> /dev/null; then
        if pg_isready -h "$DB_HOST" -p "$DB_PORT" &> /dev/null; then
            print_success "PostgreSQL is running"
            return 0
        else
            print_error "PostgreSQL is not responding"
            print_info "Please start PostgreSQL: sudo systemctl start postgresql"
            exit 1
        fi
    else
        print_warning "pg_isready not found, skipping PostgreSQL check"
    fi
}

# Create database if it doesn't exist
create_database() {
    print_header "Creating Database"

    # Check if database exists
    if PGPASSWORD="$DB_PASS" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -lqt | cut -d \| -f 1 | grep -qw "$DB_NAME"; then
        print_info "Database '$DB_NAME' already exists"
    else
        print_info "Creating database '$DB_NAME'..."
        PGPASSWORD="$DB_PASS" createdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" "$DB_NAME"
        print_success "Database '$DB_NAME' created"
    fi
}

# Check if virtual environment exists
check_venv() {
    print_header "Checking Virtual Environment"

    if [ ! -d "venv" ]; then
        print_error "Virtual environment not found!"
        print_info "Creating virtual environment..."
        python3 -m venv venv
        print_success "Virtual environment created"

        print_info "Installing dependencies..."
        source venv/bin/activate
        pip install -r requirements.txt
        print_success "Dependencies installed"
    else
        print_success "Virtual environment found"
        source venv/bin/activate
    fi
}

# Run migrations
run_migrations() {
    print_header "Running Database Migrations"

    # Activate virtual environment if not already active
    if [ -z "$VIRTUAL_ENV" ]; then
        source venv/bin/activate
    fi

    print_info "Running alembic upgrade head..."
    alembic upgrade head
    print_success "Migrations completed"
}

# Check migration status
check_migrations() {
    print_header "Migration Status"

    if [ -z "$VIRTUAL_ENV" ]; then
        source venv/bin/activate
    fi

    echo ""
    alembic current
    echo ""
}

# Seed sample data
seed_data() {
    print_header "Seeding Sample Data"

    if [ -z "$VIRTUAL_ENV" ]; then
        source venv/bin/activate
    fi

    read -p "Do you want to seed the database with sample data? (y/N): " -n 1 -r
    echo

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Seeding database..."
        python scripts/seed_sample_data.py
        print_success "Sample data loaded"
    else
        print_info "Skipping sample data"
    fi
}

# Verify database setup
verify_setup() {
    print_header "Verifying Database Setup"

    PGPASSWORD="$DB_PASS" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" << EOF
\echo 'Tables in database:'
\dt

\echo ''
\echo 'Views in database:'
\dv

\echo ''
\echo 'Record counts:'
SELECT 'users' as table_name, COUNT(*) as count FROM users
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'employees', COUNT(*) FROM employees
UNION ALL
SELECT 'departments', COUNT(*) FROM departments
UNION ALL
SELECT 'sales_transactions', COUNT(*) FROM sales_transactions
UNION ALL
SELECT 'orders', COUNT(*) FROM orders;
EOF

    print_success "Database verification complete"
}

# Main script
main() {
    print_header "Query Bot AI - Database Setup"

    # Load environment
    load_env
    parse_db_url

    # Check PostgreSQL
    check_postgres

    # Create database
    create_database

    # Check virtual environment
    check_venv

    # Run migrations
    run_migrations

    # Check migration status
    check_migrations

    # Seed data (optional)
    seed_data

    # Verify setup
    verify_setup

    # Success message
    print_header "Setup Complete!"
    print_success "Database is ready to use"
    print_info "Start the application with: ./start_dev.sh"
}

# Run main function
main
