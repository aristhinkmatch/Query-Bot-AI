# Running and Testing the Query Bot AI System

## Overview

This document provides detailed instructions on how to run, test, and deploy the Query Bot AI system with its RAG (Retrieval-Augmented Generation) capabilities.

## Prerequisites

- Docker and Docker Compose
- Python 3.8+
- Qroq API key (recommended) or OpenAI API key (for backward compatibility)
- PostgreSQL (if running without Docker)
- At least 4GB RAM for the embedding models

## Architecture Components

The system consists of three main services:
1. **Application Service**: FastAPI application with AI agent and RAG capabilities
2. **Database Service**: PostgreSQL for storing queries and results
3. **Vector Database Service**: Qdrant for storing and searching embeddings

## Running with Docker Compose (Recommended)

### 1. Clone and Setup
```bash
git clone <repository-url>
cd query-bot-ai

# Copy and edit environment file
cp .env.example .env
nano .env  # Add your API keys and database URL
```

### 2. Start All Services

If you have docker-compose v2.x installed:
```bash
# Build and start all services (app, PostgreSQL, Qdrant)
docker compose up --build  # Note: no hyphen in newer versions

# To run in background
docker compose up -d --build
```

If you're using the older docker-compose v1.x and encountering distutils errors, you can:
1. Update to the newer version: `pip install docker-compose`
2. Or use Docker directly with the provided compose file

### 3. Verify Services
```bash
# Check running services
docker-compose ps

# View logs
docker-compose logs -f app  # Application logs
docker-compose logs -f qdrant  # Qdrant logs
docker-compose logs -f db  # Database logs
```

## Development Environment Setup

### 1. System Dependencies
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3.12-venv python3-pip postgresql-client

# Start PostgreSQL (if not using Docker)
sudo systemctl start postgresql
```

### 2. Python Environment
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Setup
```bash
# Run database migrations
alembic upgrade head

# Optional: Seed with test data
python scripts/seed_db.py
```

### 4. Start Services Manually

#### Terminal 1: Start Qdrant
```bash
docker run -p 6333:6333 -v $(pwd)/qdrant_data:/qdrant/storage qdrant/qdrant:latest
```

#### Terminal 2: Start the Application
```bash
source venv/bin/activate
python src/main.py
```

## Configuration

### Environment Variables

Complete the `.env` file with these settings:

```
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost/querybot

# AI Configuration (Qroq is recommended)
QROQ_API_KEY=your-qroq-api-key-here
QROQ_API_BASE=https://api.qroq.com/v1  # Optional: custom API endpoint

# For backward compatibility with OpenAI
OPENAI_API_KEY=your-openai-api-key-here

# Vector Database (Qdrant) Configuration
QDRANT_URL=http://localhost:6333  # Use http://qdrant:6333 if in Docker
QDRANT_API_KEY=your-qdrant-api-key-here  # Optional: Qdrant API key

# Application Configuration
DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production
```

## API Usage

### Health Check
```bash
curl http://localhost:8000/health
```

### Query Database (Natural Language)
```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer your-api-key" \
     -d '{"natural_language_query": "Show me all users"}'
```

### Perform Analytics
```bash
curl -X POST "http://localhost:8000/analytics" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer your-api-key" \
     -d '{"query_id": 1, "analysis_type": "basic"}'
```

### Get Query History
```bash
curl -X GET "http://localhost:8000/queries?page=1&per_page=10" \
     -H "Authorization: Bearer your-api-key"
```

## Testing

### Run Unit Tests
```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests
python scripts/run_tests.py

# Or run with pytest directly
pytest

# Run tests with coverage
pytest --cov=src --cov-report=html
```

### Run Specific Tests
```bash
# Test API endpoints
pytest tests/test_api.py

# Test agent functionality
pytest tests/test_agent.py

# Test RAG functionality
pytest tests/test_rag.py
```

### Code Quality Checks
```bash
# Activate virtual environment
source venv/bin/activate

# Run all quality checks
python scripts/check_quality.py

# Or run individual checks
ruff check src/ tests/
mypy src/
black --check src/ tests/
```

## RAG System Configuration

### Schema Loading
- Database schema is automatically loaded into Qdrant when the QueryAgent starts
- Schema information is cached in memory for performance
- Changes to database schema require restart of the QueryAgent

### Query Examples
- Successful queries are stored in the Qdrant database
- Similar queries will retrieve relevant examples to improve accuracy
- The system learns from previous successful queries

### Embedding Model
- Uses `all-MiniLM-L6-v2` model for generating embeddings
- Model is loaded once at startup (approximately 80MB)
- Handles semantic similarity between natural language and database schemas

## Troubleshooting

### Common Issues

**Qdrant Connection Error**
- Ensure Qdrant service is running
- Check QDRANT_URL in environment variables
- Verify network connectivity between services

**API Key Issues**
- Verify QROQ_API_KEY or OPENAI_API_KEY in .env file
- Check API key permissions and credits
- Ensure API keys are not expired

**Database Connection**
- Check DATABASE_URL in .env file
- Ensure PostgreSQL is running and accessible
- Verify database credentials

**Docker Issues**
```bash
# Check container status
docker compose ps  # Newer versions
# or
docker-compose ps  # Older versions

# View container logs
docker compose logs app
docker compose logs qdrant  
docker compose logs db

# Restart specific service
docker compose restart qdrant
```

**Docker Compose Compatibility**
If you encounter "ModuleNotFoundError: No module named 'distutils'" error:
- This is due to using an old version of docker-compose with Python 3.12+
- Update with: `pip install --upgrade docker-compose`
- Or use the newer syntax: `docker compose` (without hyphen)
- Alternative: Install docker-compose from your OS package manager

## Monitoring

### Application Metrics
- Application logs are available via Docker logs
- Performance metrics logged for each query
- Error tracking and reporting

### Service Status
```bash
# Health check endpoint
curl http://localhost:8000/health

# Platform statistics
curl http://localhost:8000/stats
```

## Shutdown

### Docker Compose
```bash
# Stop services
docker compose down  # Newer versions
# or
docker-compose down  # Older versions

# Stop and remove volumes (resets data)
docker compose down -v
```

### Manual Setup
- Ctrl+C in application terminal
- Stop Qdrant container separately if running manually