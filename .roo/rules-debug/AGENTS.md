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