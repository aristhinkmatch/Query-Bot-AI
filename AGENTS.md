# AGENTS.md

This file provides guidance to agents when working with code in this repository.

## Non-Obvious Commands and Patterns

- **Quality checks**: Run `python scripts/check_quality.py` (not direct ruff/mypy/black commands) - it handles paths and timeouts properly
- **Test execution**: Use `python scripts/run_tests.py` for coverage reporting and proper environment setup
- **Database migrations**: Must be run from project root directory with `alembic upgrade head`
- **Development environment**: Use `scripts/setup_dev.sh` - it's Ubuntu/Debian specific and requires sudo for apt packages
- **Environment setup**: Scripts expect virtual environment in `venv/` directory in project root

## Project-Specific Conventions

- **Test database**: Tests use SQLite (sqlite:///./test.db) even if PostgreSQL is available in development
- **Cache implementation**: In-memory cache with TTL in `src/cache.py` - not Redis or external cache
- **API key handling**: Qroq API key required for agent functionality (QROQ_API_KEY) - tests use mock key "test-key"
- **Config loading**: Uses Pydantic BaseSettings in `src/config.py` - environment variables expected with specific naming
- **Backward compatibility**: OpenAI API key still supported via OPENAI_API_KEY for legacy configurations
- **RAG system**: Qdrant vector DB with semantic search in `src/rag.py` for enhanced context

## Architecture Patterns

- **Dependency injection**: FastAPI uses Depends() pattern extensively in `src/main.py`
- **Middleware**: Custom logging and rate limiting middleware in `src/middleware.py`
- **Cache decorator**: `@cached(ttl_seconds=300)` available for async functions
- **Agent initialization**: QueryAgent uses Qroq API by default, with OpenAI fallback
- **RAG integration**: Context retrieval from vector database enhances query processing

## Critical File Locations

- Main application: `src/main.py` (FastAPI app initialization)
- Database models: `src/models.py` (SQLAlchemy Base classes)
- Validation schemas: `src/validation.py` (Pydantic models)
- Configuration: `src/config.py` (Settings class)
- AI Agent: `src/agent.py` (Qroq API integration)
- RAG System: `src/rag.py` (Qdrant vector database integration)
- Middleware: `src/middleware.py` (Logging and rate limiting)
- Alembic migrations: `alembic/versions/` (database schema changes)

This project follows FastAPI + SQLAlchemy patterns but has custom scripts and environment setup that differ from standard approaches.