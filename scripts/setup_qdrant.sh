#!/bin/bash
# Setup Qdrant Vector Database
# Can be run in Docker or as standalone service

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
echo -e "${BLUE}Qdrant Vector Database Setup${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# Load environment
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
else
    print_warning ".env file not found! Will use default settings."
fi

# Check if Docker is available
if command -v docker &> /dev/null; then
    DOCKER_AVAILABLE=true
else
    DOCKER_AVAILABLE=false
    print_warning "Docker not found"
fi

# Menu for setup method
echo "Choose Qdrant setup method:"
echo "1) Docker container (recommended)"
echo "2) Use existing Qdrant service"
echo "3) Skip Qdrant setup (use in-memory mode)"
read -p "Enter choice [1-3]: " choice

case $choice in
    1)
        if [ "$DOCKER_AVAILABLE" = false ]; then
            print_error "Docker is required for this option"
            exit 1
        fi

        print_info "Setting up Qdrant with Docker..."

        # Check if Qdrant container already exists
        if docker ps -a | grep -q qdrant; then
            print_info "Qdrant container already exists"

            # Check if it's running
            if docker ps | grep -q qdrant; then
                print_success "Qdrant is already running"
            else
                print_info "Starting existing Qdrant container..."
                docker start qdrant
                print_success "Qdrant container started"
            fi
        else
            print_info "Creating new Qdrant container..."

            # Create Qdrant container
            docker run -d \
                --name qdrant \
                -p 6333:6333 \
                -p 6334:6334 \
                -v qdrant_storage:/qdrant/storage \
                qdrant/qdrant:latest

            print_success "Qdrant container created and started"
        fi

        # Wait for Qdrant to be ready
        print_info "Waiting for Qdrant to be ready..."
        sleep 5

        # Test connection
        if curl -s http://localhost:6333/health > /dev/null; then
            print_success "Qdrant is healthy and ready!"
        else
            print_error "Failed to connect to Qdrant"
            exit 1
        fi

        # Update .env file if it exists
        if [ -f .env ]; then
            if grep -q "QDRANT_URL" .env; then
                print_info "QDRANT_URL already in .env"
            else
                echo "" >> .env
                echo "# Qdrant Vector Database" >> .env
                echo "QDRANT_URL=http://localhost:6333" >> .env
                print_success "Added QDRANT_URL to .env"
            fi
        fi

        print_info "Qdrant Web UI available at: http://localhost:6333/dashboard"
        ;;

    2)
        print_info "Using existing Qdrant service"

        # Prompt for Qdrant URL
        read -p "Enter Qdrant URL (e.g., http://localhost:6333): " qdrant_url
        read -p "Enter Qdrant API key (leave empty if none): " qdrant_api_key

        # Test connection
        print_info "Testing connection to $qdrant_url..."
        if curl -s "$qdrant_url/health" > /dev/null; then
            print_success "Connection successful!"
        else
            print_error "Failed to connect to $qdrant_url"
            exit 1
        fi

        # Update .env file
        if [ -f .env ]; then
            if grep -q "QDRANT_URL" .env; then
                sed -i "s|QDRANT_URL=.*|QDRANT_URL=$qdrant_url|" .env
            else
                echo "" >> .env
                echo "# Qdrant Vector Database" >> .env
                echo "QDRANT_URL=$qdrant_url" >> .env
            fi

            if [ ! -z "$qdrant_api_key" ]; then
                if grep -q "QDRANT_API_KEY" .env; then
                    sed -i "s|QDRANT_API_KEY=.*|QDRANT_API_KEY=$qdrant_api_key|" .env
                else
                    echo "QDRANT_API_KEY=$qdrant_api_key" >> .env
                fi
            fi

            print_success "Updated .env with Qdrant configuration"
        fi
        ;;

    3)
        print_info "Skipping Qdrant setup - will use in-memory mode"
        print_warning "RAG features will not be available"
        ;;

    *)
        print_error "Invalid choice"
        exit 1
        ;;
esac

echo ""
print_success "Qdrant setup complete!"
echo ""
print_info "Next steps:"
print_info "  1. Run: ./scripts/initialize_rag.sh to initialize RAG collections"
print_info "  2. Start the application: ./start_dev.sh"
print_info "  3. Check RAG status: curl http://localhost:8000/rag/health"
echo ""
