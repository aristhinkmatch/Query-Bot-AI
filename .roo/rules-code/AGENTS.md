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