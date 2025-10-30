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