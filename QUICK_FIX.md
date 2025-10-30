# Quick Fix - Dependency Error

## If you see: `ImportError: cannot import name 'cached_download'`

Run these commands:

```bash
# Fix dependencies
source venv/bin/activate
pip install --upgrade sentence-transformers==2.7.0 huggingface-hub==0.23.0

# Restart application
./start_dev.sh
```

## If RAG initialization hangs (first time only)

**This is normal!** First run downloads embedding model (~80MB).

Wait 1-2 minutes, or run in background:

```bash
# Initialize RAG in background
source venv/bin/activate
nohup python scripts/init_rag_collections.py > rag_init.log 2>&1 &

# Check progress
tail -f rag_init.log

# When done (shows "✅ RAG initialization complete!"), start app
./start_dev.sh
```

## Quick Test

```bash
# After fixes, test that imports work:
source venv/bin/activate
python -c "from src.rag import RAGService; print('✅ Fixed!')"
```

That's it! 🎉

---

For detailed troubleshooting, see: `DEPENDENCY_FIX.md`
