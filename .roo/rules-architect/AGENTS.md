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