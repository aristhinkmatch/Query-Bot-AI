# Query Bot AI - Project Context

## Project Overview

The Query Bot AI project is an intelligent platform that uses AI agents to query databases and serve analytical insights through APIs. It transforms natural language queries into SQL, processes them against databases, and provides analytical insights through a FastAPI-based REST API.

## Key Technologies

- **Backend Framework**: FastAPI
- **Database**: SQLAlchemy ORM (supports PostgreSQL/MySQL)
- **AI/ML**: LangChain for AI agents, OpenAI integration, Pandas for analytics
- **Visualization**: Plotly for data visualization
- **Containerization**: Docker and Docker Compose
- **Testing**: Pytest with TestClient
- **Code Quality**: Ruff, MyPy, Black

## Architecture

The platform follows a modular architecture with these key components:

- **Agent System** (`src/agent.py`): AI-powered natural language to SQL conversion using LangChain and OpenAI
- **Analytics Engine** (`src/analytics.py`): Data analysis and visualization capabilities
- **API Layer** (`src/main.py`): FastAPI endpoints for querying and analytics
- **Database Layer** (`src/database.py`, `src/models.py`): SQLAlchemy ORM models and database connection
- **Configuration** (`src/config.py`): Pydantic-based settings management
- **Validation** (`src/validation.py`): Pydantic models for request/response validation
- **Authentication** (`src/auth.py`): API key-based authentication
- **Caching** (`src/cache.py`): In-memory TTL caching implementation
- **Middleware** (`src/middleware.py`): Logging and rate limiting

## Environment Setup

The project requires these environment variables:

```
DATABASE_URL=postgresql://user:password@localhost/querybot
OPENAI_API_KEY=your-openai-api-key-here
DEBUG=True
SECRET_KEY=your-secret-key-here
```

## Building and Running

### Prerequisites
- Python 3.8+
- PostgreSQL database
- OpenAI API key

### Setup Commands
1. Create virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up database:
   ```bash
   alembic upgrade head
   ```

4. Start the application:
   ```bash
   python src/main.py
   ```

### Docker Setup
```bash
docker-compose up --build
```

## Key Endpoints

- `POST /query` - Process natural language queries
- `POST /analytics` - Perform analytics on query results
- `GET /queries` - Get paginated list of queries
- `GET /health` - Health check endpoint
- `GET /stats` - Platform statistics

## Development Conventions

- Use `python scripts/check_quality.py` for code quality checks
- Use `python scripts/run_tests.py` for running tests with coverage
- Code follows PEP 8 standards with Ruff, MyPy, and Black formatting
- All API endpoints require authentication via Bearer token
- Database migrations are handled with Alembic
- Test database uses SQLite (sqlite:///./test.db) even if PostgreSQL is available in development

## Project Limitations

Currently, the platform code is production-ready, but environment restrictions prevent package installation and execution. The development environment requires:
- `python3-venv` package installation (requires sudo)
- Access to pip for dependency installation
- Proper system package management access

## Testing

The project has a comprehensive test suite using pytest that includes:
- API endpoint tests
- Authentication tests
- Validation tests
- Cache functionality tests
- Agent functionality tests (with mocking)

Tests can be run with:
```bash
pytest
```

Or with coverage:
```bash
pytest --cov=src --cov-report=html
```

## Security Features

- Input validation to prevent SQL injection
- Rate limiting (60 requests/minute)
- Authentication required for all endpoints
- Secure configuration management
- Error handling without information leakage

# Architect Mode Rules

## Non-Obvious Architectural Constraints

- **LangChain integration**: `src/agent.py` uses LangChain agents which require OpenAI API key - the agent functionality completely breaks without it
- **Database abstraction**: Tests use SQLite despite PostgreSQL being configured for development - this breaks standard FastAPI/SQLAlchemy patterns
- **Custom middleware**: `src/middleware.py` implements logging and rate limiting that affects all routes - cannot be easily bypassed
- **Cache implementation**: In-memory cache in `src/cache.py` with async cleanup - not suitable for distributed systems
- **Dependency injection**: Extensive use of FastAPI Depends() pattern in `src/main.py` - makes testing and mocking complex

## Architectural Decisions

- **Singleton patterns**: QueryAgent and AnalyticsEngine are instantiated per request in routes - creates tight coupling
- **Mixed validation**: Pydantic models in `src/validation.py` with custom validators mixed with standard validation
- **Middleware layering**: LoggingMiddleware and RateLimitMiddleware process all requests - affects performance monitoring
- **Configuration management**: Pydantic BaseSettings in `src/config.py` expects specific environment variables

## Hidden Dependencies

- **Scripts dependency**: All quality checks and testing go through custom scripts - `scripts/check_quality.py`, `scripts/run_tests.py`
- **Database migrations**: Alembic setup requires running from project root - cannot be moved to different directory structure
- **Test environment**: Mock environment variables in `scripts/run_tests.py` - OpenAI_API_KEY=test-key is hardcoded

## Performance Bottlenecks

- **Analytics processing**: `src/analytics.py` loads entire datasets into pandas DataFrames - memory intensive operations
- **Cache cleanup**: Background task in `src/cache.py` runs every 60 seconds - adds overhead during high-traffic periods
- **Rate limiting**: In-memory rate limiter doesn't scale across multiple instances - deployment limitation

## System Integration Points

- **Health checks**: `/health` endpoint tests actual database connectivity - goes beyond simple app health
- **API key validation**: Multiple points where OpenAI key is required - no graceful degradation
- **Response formats**: Inconsistent return types (strings vs dictionaries) across endpoints

# Ask Mode Rules

## Non-Obvious Documentation Context

- **API endpoints**: Main FastAPI routes in `src/main.py` - `/query`, `/analytics`, `/queries`, `/health`, `/stats`
- **Data flow**: Query processing goes: Request → Validation (`src/validation.py`) → Agent (`src/agent.py`) → Database (`src/database.py`)
- **Agent capabilities**: `src/agent.py` has two modes - SQL queries and natural language processing (NL queries)
- **Analytics features**: `src/analytics.py` provides basic stats and visualizations using pandas and plotly
- **Authentication**: JWT-based auth in `src/auth.py` - check API key validation patterns

## Counterintuitive Structure

- **Database models**: `src/models.py` contains SQLAlchemy models for Query and AnalyticsResult
- **Validation schemas**: `src/validation.py` has Pydantic models with custom validators (not just basic validation)
- **Configuration**: `src/config.py` uses Pydantic BaseSettings - environment variables with specific naming
- **Middleware layers**: `src/middleware.py` handles logging and rate limiting - affects all API responses

## Hidden Documentation

- **Test patterns**: See `scripts/run_tests.py` for test execution - uses SQLite for tests despite PostgreSQL in development
- **Quality checks**: `scripts/check_quality.py` is the single source of truth for linting, type checking, formatting
- **Development setup**: `scripts/setup_dev.sh` is Ubuntu/Debian specific - won't work on macOS/Windows
- **Database migrations**: Alembic configuration in `alembic.ini` - migrations in `alembic/versions/`

## API Documentation Context

- **OpenAI integration**: LangChain agents require OpenAI API key - functionality breaks without it
- **Response formats**: Query results return strings, analytics returns dictionaries with processed data
- **Error handling**: HTTP exceptions with specific status codes - check `src/main.py` patterns
- **Caching**: `@cached` decorator in `src/cache.py` - 300-second TTL by default

# Code Mode Rules

## Non-Obvious Coding Patterns

- **Import structure**: Always check dependencies in `src/agent.py` - uses LangChain agents which require specific initialization patterns
- **Cache decorator**: Use `@cached(ttl_seconds=300)` from `src/cache.py` instead of manual caching - it's async-aware and handles TTL automatically
- **Database patterns**: Always use `Session = Depends(get_db)` pattern in FastAPI routes - custom session management in `src/database.py`
- **Error handling**: Routes use try/catch blocks in `src/main.py` with specific HTTPException patterns - don't use generic error handling
- **QueryAgent initialization**: Found in `src/main.py` routes as singletons - don't create multiple instances

## Required Import Patterns

- FastAPI imports: `from fastapi import Depends, HTTPException, status` (standard pattern in `src/auth.py`)
- SQLAlchemy imports: Check `src/database.py` and `src/models.py` for model definitions
- Validation: Use Pydantic models from `src/validation.py` - they have custom validators

## Critical Dependencies

- **LangChain integration**: `src/agent.py` requires OpenAI API key setup for functionality
- **Analytics**: `src/analytics.py` uses pandas for data processing - handle DataFrame operations carefully
- **Middleware**: Custom middleware in `src/middleware.py` for logging and rate limiting - affects all requests

# Debug Mode Rules

## Non-Obvious Debugging Patterns

- **Database connectivity**: Health check endpoint at `/health` in `src/main.py` - it actually tests DB connection, not just app health
- **Test environment**: Tests run with SQLite database (sqlite:///./test.db) even if PostgreSQL is configured for dev
- **Cache debugging**: SimpleCache in `src/cache.py` has async cleanup that runs every 60 seconds - check for stale cache issues
- **Rate limiting**: RateLimitMiddleware in `src/middleware.py` defaults to 60 requests/minute - watch for 429 errors
- **API key validation**: Mock API key "test-key" used in tests - real OpenAI key required for functionality

## Debug Logging

- **Request logging**: LoggingMiddleware in `src/middleware.py` captures all requests - check logs for failed LangChain operations
- **Error patterns**: LangChain agents in `src/agent.py` can fail silently - check for API key issues and network timeouts
- **SQLAlchemy queries**: Database session management in `src/database.py` - watch for uncommitted transactions
- **Validation errors**: Pydantic validators in `src/validation.py` can fail validation without clear error messages

## Environment-Specific Issues

- **Development setup**: `scripts/setup_dev.sh` is Ubuntu/Debian specific - won't work on other systems
- **Virtual environment**: Must use `venv/` directory in project root, not system-wide Python
- **Database migrations**: Run `alembic upgrade head` from project root directory, not from subdirectories
- **Test isolation**: Each test run creates `test.db` file - clean up between test runs

## Performance Monitoring

- **Analytics operations**: `src/analytics.py` uses pandas operations - can be memory intensive
- **Cache hits**: Monitor cache utilization in `src/cache.py` - in-memory cache, not distributed
- **Rate limiting**: Monitor request patterns to avoid hitting rate limits in production