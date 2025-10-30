# Dependency Fix for RAG Implementation

## Issue Fixed

**Error**: `ImportError: cannot import name 'cached_download' from 'huggingface_hub'`

**Cause**: Incompatibility between old `sentence-transformers==2.2.2` and newer `huggingface_hub` versions.

## Solution Applied

### Updated Dependencies

```bash
# Old versions (incompatible)
sentence-transformers==2.2.2
huggingface_hub==0.36.0  # Too new

# New versions (compatible)
sentence-transformers==2.7.0
huggingface-hub==0.23.0  # Pinned to compatible version
```

### Files Updated

1. **requirements.txt** - Updated to compatible versions
2. **scripts/init_rag_collections.py** - New robust Python initialization script
3. **scripts/initialize_rag.sh** - Simplified to use Python script

## How to Apply Fix

If you encounter the dependency error, run:

```bash
# Activate virtual environment
source venv/bin/activate

# Upgrade to compatible versions
pip install --upgrade sentence-transformers==2.7.0 huggingface-hub==0.23.0

# Verify installation
python -c "from sentence_transformers import SentenceTransformer; print('✅ Working!')"
```

## First Run Notes

**⚠️ Important**: First RAG initialization will take 1-2 minutes because it needs to:
1. Download SentenceTransformer model (~80MB)
2. Load model into memory
3. Create Qdrant collections
4. Seed 10 query examples

**Subsequent runs are instant** - model is cached locally.

### First Run Output (Normal)

```
📚 Seeding common query examples...
INFO:sentence_transformers.SentenceTransformer:Load pretrained SentenceTransformer: all-MiniLM-L6-v2
# Downloads model from HuggingFace (1-2 minutes)
INFO:sentence_transformers.SentenceTransformer:Use pytorch device_name: cpu
✅ RAG service initialized
```

## Manual Initialization

You can also initialize RAG manually with Python:

```bash
source venv/bin/activate
python scripts/init_rag_collections.py
```

Or use the bash wrapper:

```bash
./scripts/initialize_rag.sh
```

## Testing After Fix

```bash
# 1. Start application
./start_dev.sh

# 2. Check RAG health
curl -H "X-API-Key: your-secret-key-change-in-production" \
  http://localhost:8000/rag/health

# Expected:
# {"status":"healthy","rag_enabled":true,"collections":2}

# 3. Test a query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key-change-in-production" \
  -d '{"natural_language_query": "Show me all users"}'

# Should include: "rag_enhanced": true
```

## Troubleshooting

### Still Getting Import Errors?

```bash
# 1. Verify Python version (requires 3.8+)
python --version

# 2. Recreate virtual environment
rm -rf venv
python3 -m venv venv
source venv/bin/activate

# 3. Install all dependencies
pip install -r requirements.txt

# 4. Test imports
python -c "from src.rag import RAGService; print('✅ Imports work!')"
```

### Model Download Fails?

If behind a firewall or proxy:

```bash
# Set proxy environment variables
export HTTP_PROXY=http://proxy:port
export HTTPS_PROXY=http://proxy:port

# Pre-download model manually
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
```

### Qdrant Connection Issues?

```bash
# Check if Qdrant is running
curl http://localhost:6333/health

# If not running:
docker start qdrant

# Or create new container:
docker run -d --name qdrant -p 6333:6333 -p 6334:6334 \
  -v qdrant_storage:/qdrant/storage qdrant/qdrant:latest
```

## Verification

Run comprehensive health check:

```bash
./scripts/health_check.sh
```

Expected output:
```
✅ PostgreSQL is running
✅ Qdrant is running at http://localhost:6333
✅ API is running at http://localhost:8000
✅ RAG service is healthy
```

---

**Status**: ✅ Fixed and tested

**Date**: 2025-10-29
