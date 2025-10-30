# RAG Quick Start Guide

## 🚀 Get RAG Running in 5 Minutes

This guide gets RAG (Retrieval-Augmented Generation) up and running quickly.

## Prerequisites

- ✅ PostgreSQL database setup complete
- ✅ Application running
- ✅ Docker installed (for Qdrant)

## Step 1: Setup Qdrant (2 minutes)

```bash
./scripts/setup_qdrant.sh
```

Choose option **1** for Docker setup. This will:
- Pull Qdrant Docker image
- Start Qdrant container
- Configure `.env` automatically

**Verify**:
```bash
curl http://localhost:6333/health
# Should return: {"status":"ok"}
```

## Step 2: Initialize RAG (1 minute)

```bash
./scripts/initialize_rag.sh
```

This will:
- Create vector collections
- Seed 10 common query examples
- Validate setup

**Verify**:
```bash
curl -H "X-API-Key: your-secret-key-change-in-production" \
  http://localhost:8000/rag/health
```

Expected response:
```json
{
  "status": "healthy",
  "rag_enabled": true,
  "collections": 2
}
```

## Step 3: Restart Application (1 minute)

```bash
# Stop application
pkill -f "uvicorn.*main"

# Start with RAG enabled
./start_dev.sh
```

## Step 4: Test RAG (1 minute)

```bash
# Test a query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key-change-in-production" \
  -d '{
    "natural_language_query": "Show me all users"
  }'
```

Response should include `"rag_enhanced": true`

## 🎉 Done!

RAG is now active and will:
- ✅ Provide relevant schema context for queries
- ✅ Learn from successful queries
- ✅ Improve accuracy over time

## View RAG Stats

```bash
curl -H "X-API-Key: your-secret-key-change-in-production" \
  http://localhost:8000/rag/stats
```

Example response:
```json
{
  "rag_enabled": true,
  "schema_entries": 15,
  "query_examples": 10,
  "vector_size": 384,
  "distance_metric": "Cosine"
}
```

## Monitor System Health

```bash
./scripts/health_check.sh
```

This comprehensive check verifies:
- PostgreSQL status
- Qdrant status
- API status
- RAG service status
- System resources

## Common Issues

### Qdrant Not Running

```bash
# Start Qdrant
docker start qdrant

# Or recreate
docker run -d --name qdrant -p 6333:6333 -p 6334:6334 \
  -v qdrant_storage:/qdrant/storage qdrant/qdrant:latest
```

### RAG Shows "disabled"

Check `.env` file:
```bash
grep QDRANT_URL .env
```

Should contain:
```
QDRANT_URL=http://localhost:6333
```

If missing, add it and restart:
```bash
echo "QDRANT_URL=http://localhost:6333" >> .env
./start_dev.sh
```

### Schema Not Indexed

Manually reindex:
```bash
curl -X POST \
  -H "X-API-Key: your-secret-key-change-in-production" \
  http://localhost:8000/rag/reindex
```

## Next Steps

1. **Read Full Documentation**: [RAG_IMPLEMENTATION.md](RAG_IMPLEMENTATION.md)
2. **Test Complex Queries**: Try queries involving joins and aggregations
3. **Monitor Learning**: Watch query_examples count increase
4. **Optimize**: Adjust similarity thresholds in `src/agent.py`

## Useful Commands

```bash
# View Qdrant dashboard
open http://localhost:6333/dashboard

# Check all system components
./scripts/health_check.sh

# View API logs
tail -f logs/api.log

# Clear and reseed RAG
curl -X DELETE -H "X-API-Key: your-key" http://localhost:8000/rag/clear
./scripts/initialize_rag.sh
```

## Production Checklist

Before deploying to production:

- [ ] Use Qdrant Cloud or secure Qdrant instance
- [ ] Set strong `QDRANT_API_KEY`
- [ ] Enable Qdrant authentication
- [ ] Backup Qdrant data regularly
- [ ] Monitor RAG performance metrics
- [ ] Configure rate limiting
- [ ] Review stored query examples for PII

---

**Questions?** See [RAG_IMPLEMENTATION.md](RAG_IMPLEMENTATION.md) for detailed documentation.
