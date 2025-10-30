#!/bin/bash
# Comprehensive Health Check Script
# Checks all system components: PostgreSQL, Qdrant, API, and RAG

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }
print_header() { echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; echo -e "${CYAN}$1${NC}"; echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; }

# Configuration
API_URL="${API_URL:-http://localhost:8000}"
API_KEY="${API_KEY:-your-secret-key-change-in-production}"

echo ""
print_header "🏥 Query Bot AI - System Health Check"
echo ""

# Load environment
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    print_info "Environment loaded from .env"
else
    print_warning ".env file not found, using defaults"
fi

# Parse DATABASE_URL if available
if [ ! -z "$DATABASE_URL" ]; then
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
fi

# Track overall status
OVERALL_STATUS="healthy"

# 1. Check PostgreSQL
echo ""
print_header "1️⃣  PostgreSQL Database"
if [ ! -z "$DB_HOST" ]; then
    if pg_isready -h "$DB_HOST" -p "$DB_PORT" &> /dev/null; then
        print_success "PostgreSQL is running on $DB_HOST:$DB_PORT"

        # Check database exists
        if psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -lqt | cut -d \| -f 1 | grep -qw "$DB_NAME"; then
            print_success "Database '$DB_NAME' exists"

            # Check table count
            TABLE_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';")
            print_info "Tables in database: $TABLE_COUNT"

            # Check some key tables
            USERS_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM users;" 2>/dev/null || echo "0")
            QUERIES_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM queries;" 2>/dev/null || echo "0")
            print_info "Records: users=$USERS_COUNT, queries=$QUERIES_COUNT"
        else
            print_error "Database '$DB_NAME' does not exist"
            OVERALL_STATUS="degraded"
        fi
    else
        print_error "PostgreSQL is not responding"
        OVERALL_STATUS="unhealthy"
    fi
else
    print_warning "DATABASE_URL not configured"
    OVERALL_STATUS="degraded"
fi

# 2. Check Qdrant
echo ""
print_header "2️⃣  Qdrant Vector Database"
if [ ! -z "$QDRANT_URL" ]; then
    if curl -s "$QDRANT_URL/health" > /dev/null 2>&1; then
        print_success "Qdrant is running at $QDRANT_URL"

        # Get collections info
        COLLECTIONS=$(curl -s "$QDRANT_URL/collections" 2>/dev/null | grep -o '"name":"[^"]*"' | wc -l || echo "0")
        print_info "Collections: $COLLECTIONS"
    else
        print_error "Qdrant is not responding at $QDRANT_URL"
        print_warning "RAG features will be disabled"
        OVERALL_STATUS="degraded"
    fi
else
    print_warning "QDRANT_URL not configured - RAG features disabled"
fi

# 3. Check API
echo ""
print_header "3️⃣  FastAPI Application"
if curl -s "$API_URL/health" > /dev/null 2>&1; then
    print_success "API is running at $API_URL"

    # Get health response
    HEALTH_RESPONSE=$(curl -s "$API_URL/health")
    echo "$HEALTH_RESPONSE" | grep -q '"status":"healthy"' && print_success "API health check passed" || print_warning "API health check returned degraded status"

    # Check stats endpoint
    STATS_RESPONSE=$(curl -s -H "X-API-Key: $API_KEY" "$API_URL/stats" 2>/dev/null)
    if [ $? -eq 0 ]; then
        print_success "Stats endpoint accessible"
        TOTAL_QUERIES=$(echo "$STATS_RESPONSE" | grep -o '"total_queries":[0-9]*' | grep -o '[0-9]*' || echo "0")
        print_info "Total queries processed: $TOTAL_QUERIES"
    else
        print_warning "Stats endpoint not accessible (check API key)"
    fi
else
    print_error "API is not responding at $API_URL"
    print_info "Start the API with: ./start_dev.sh or ./start_production.sh"
    OVERALL_STATUS="unhealthy"
fi

# 4. Check RAG Status (if API is running)
echo ""
print_header "4️⃣  RAG Service"
if curl -s "$API_URL/health" > /dev/null 2>&1; then
    RAG_HEALTH=$(curl -s -H "X-API-Key: $API_KEY" "$API_URL/rag/health" 2>/dev/null)

    if echo "$RAG_HEALTH" | grep -q '"status":"healthy"'; then
        print_success "RAG service is healthy"

        # Get RAG stats
        RAG_STATS=$(curl -s -H "X-API-Key: $API_KEY" "$API_URL/rag/stats" 2>/dev/null)
        if [ $? -eq 0 ]; then
            SCHEMA_ENTRIES=$(echo "$RAG_STATS" | grep -o '"schema_entries":[0-9]*' | grep -o '[0-9]*' || echo "0")
            QUERY_EXAMPLES=$(echo "$RAG_STATS" | grep -o '"query_examples":[0-9]*' | grep -o '[0-9]*' || echo "0")
            print_info "Schema entries: $SCHEMA_ENTRIES"
            print_info "Query examples: $QUERY_EXAMPLES"
        fi
    elif echo "$RAG_HEALTH" | grep -q '"status":"disabled"'; then
        print_warning "RAG service is disabled"
        print_info "To enable RAG, run: ./scripts/setup_qdrant.sh && ./scripts/initialize_rag.sh"
    else
        print_error "RAG service is unhealthy"
        OVERALL_STATUS="degraded"
    fi
else
    print_warning "Cannot check RAG status (API not running)"
fi

# 5. Check System Resources
echo ""
print_header "5️⃣  System Resources"

# Check disk space
DISK_USAGE=$(df -h . | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -lt 90 ]; then
    print_success "Disk usage: ${DISK_USAGE}%"
else
    print_warning "Disk usage: ${DISK_USAGE}% (high)"
    OVERALL_STATUS="degraded"
fi

# Check memory
if command -v free &> /dev/null; then
    MEM_USAGE=$(free | grep Mem | awk '{printf("%.0f", $3/$2 * 100)}')
    if [ $MEM_USAGE -lt 90 ]; then
        print_success "Memory usage: ${MEM_USAGE}%"
    else
        print_warning "Memory usage: ${MEM_USAGE}% (high)"
        OVERALL_STATUS="degraded"
    fi
fi

# Check if required processes are running
echo ""
print_info "Checking required processes..."
if pgrep -x "postgres" > /dev/null; then
    print_success "PostgreSQL process running"
else
    print_warning "PostgreSQL process not found"
fi

if docker ps | grep -q qdrant; then
    print_success "Qdrant Docker container running"
elif pgrep -f "qdrant" > /dev/null; then
    print_success "Qdrant process running"
else
    print_info "Qdrant not running (RAG features disabled)"
fi

if pgrep -f "uvicorn.*main" > /dev/null; then
    print_success "API server process running"
else
    print_info "API server not running"
fi

# Summary
echo ""
print_header "📊 Summary"

if [ "$OVERALL_STATUS" = "healthy" ]; then
    print_success "All systems operational ✨"
    EXIT_CODE=0
elif [ "$OVERALL_STATUS" = "degraded" ]; then
    print_warning "System operational with warnings ⚠️"
    EXIT_CODE=1
else
    print_error "System unhealthy - immediate attention required ❌"
    EXIT_CODE=2
fi

echo ""
print_info "Next steps:"
if [ "$OVERALL_STATUS" != "healthy" ]; then
    echo "  • Check the warnings/errors above"
    echo "  • Review logs: tail -f logs/*.log"
    echo "  • Restart services if needed"
fi
echo "  • View API docs: $API_URL/docs"
echo "  • Monitor RAG: curl -H 'X-API-Key: $API_KEY' $API_URL/rag/stats"
echo ""

exit $EXIT_CODE
