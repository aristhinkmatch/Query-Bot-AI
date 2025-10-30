#!/bin/bash
# Initialize RAG Collections and Seed with Examples
# This script initializes Qdrant collections and populates them with common query examples

set -e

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

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}RAG Initialization${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# Load environment
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
else
    print_error ".env file not found!"
    exit 1
fi

# Check if Qdrant URL is configured
if [ -z "$QDRANT_URL" ]; then
    print_error "QDRANT_URL not configured in .env"
    print_info "Please run: ./scripts/setup_qdrant.sh first"
    exit 1
fi

# Test Qdrant connection
print_info "Testing Qdrant connection..."
if curl -s "$QDRANT_URL/health" > /dev/null; then
    print_success "Connected to Qdrant at $QDRANT_URL"
else
    print_error "Failed to connect to Qdrant at $QDRANT_URL"
    print_info "Please ensure Qdrant is running"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_error "Virtual environment not found!"
    print_info "Please run: ./scripts/setup_database.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Run the initialization script
print_info "Initializing RAG collections..."
python scripts/init_rag_collections.py

if [ $? -ne 0 ]; then
    print_error "Failed to initialize RAG collections"
    exit 1
fi

echo ""
print_success "RAG initialization complete!"
echo ""
print_info "RAG is now ready to use. The system will:"
print_info "  • Automatically index database schema on startup"
print_info "  • Learn from successful queries"
print_info "  • Provide relevant context for new queries"
echo ""
print_info "Check RAG status:"
print_info "  curl -H 'X-API-Key: your-secret-key-change-in-production' http://localhost:8000/rag/health"
echo ""
print_info "View RAG statistics:"
print_info "  curl -H 'X-API-Key: your-secret-key-change-in-production' http://localhost:8000/rag/stats"
echo ""
