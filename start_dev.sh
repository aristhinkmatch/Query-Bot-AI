#!/bin/bash
# Development startup script for Query Bot AI

set -e  # Exit on any error

echo "🚀 Starting Query Bot AI Platform (Development Mode)..."

# Validate environment
if [ ! -f .env ]; then
    echo "⚠️  .env file not found, copying from .env.example"
    cp .env.example .env
    echo "Please update .env with your actual configuration values"
fi

if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Read environment variables from .env file, excluding comments and empty lines
while IFS= read -r line; do
    # Skip empty lines and comments
    if [[ -n "$line" && "$line" != \#* ]]; then
        # Handle inline comments by removing them
        clean_line=$(echo "$line" | sed 's/#.*//')
        if [[ -n "$clean_line" ]]; then
            export "$clean_line"
        fi
    fi
done < .env

# Activate virtual environment
source venv/bin/activate

# Install the new requirement if needed
if [ -f "requirements.txt" ]; then
    pip install google-generativeai==0.8.5
fi

# Check for API keys based on AI provider
case $AI_PROVIDER in
    "qroq")
        if [ -z "$QROQ_API_KEY" ] || [ "$QROQ_API_KEY" = "GROK" ]; then
            echo "⚠️  QROQ_API_KEY not set in .env"
            echo "    You can continue but AI functionality will not work properly without a valid API key"
            read -p "    Continue anyway? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
        ;;
    "openai")
        if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your-openai-api-key-here" ]; then
            echo "⚠️  OPENAI_API_KEY not set in .env"
            echo "    You can continue but AI functionality will not work properly without a valid API key"
            read -p "    Continue anyway? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
        ;;
    "gemini")
        if [ -z "$GEMINI_API_KEY" ] || [ "$GEMINI_API_KEY" = "your-gemini-api-key-here" ]; then
            echo "⚠️  GEMINI_API_KEY not set in .env"
            echo "    You can continue but AI functionality will not work properly without a valid API key"
            read -p "    Continue anyway? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
        ;;
    "groq")
        if [ -z "$GROQ_API_KEY" ] || [ "$GROQ_API_KEY" = "your-groq-api-key-here" ]; then
            echo "⚠️  GROQ_API_KEY not set in .env"
            echo "    You can continue but AI functionality will not work properly without a valid API key"
            read -p "    Continue anyway? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
        ;;
    *)
        # Default checks - either Qroq, OpenAI or Groq API key is required
        if [ -z "$QROQ_API_KEY" ] || [ "$QROQ_API_KEY" = "GROK" ]; then
            if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your-openai-api-key-here" ]; then
                if [ -z "$GROQ_API_KEY" ] || [ "$GROQ_API_KEY" = "your-groq-api-key-here" ]; then
                    echo "⚠️  Neither QROQ_API_KEY, OPENAI_API_KEY nor GROQ_API_KEY is set in .env"
                    echo "    You can continue but AI functionality will not work properly without a valid API key"
                    read -p "    Continue anyway? (y/N): " -n 1 -r
                    echo
                    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                        exit 1
                    fi
                fi
            fi
        fi
        ;;
esac

if [ -z "$SECRET_KEY" ] || [ "$SECRET_KEY" = "y@^7u9UUh8988" ]; then
    echo "⚠️  SECRET_KEY not set in .env"
    echo "    This is required for authentication. Continuing but security is compromised."
fi

echo "✅ Activated virtual environment"

# Install any additional requirements if needed
pip install langchain-openai google-generativeai langchain-google-genai langchain-groq

# Check RAG/Qdrant setup
echo ""
echo "🔍 Checking RAG (Vector Database) setup..."

if [ -z "$QDRANT_URL" ]; then
    echo "ℹ️  QDRANT_URL not configured - RAG features will be disabled"
    echo "   To enable RAG for enhanced query accuracy:"
    echo "   1. Run: ./scripts/setup_qdrant.sh"
    echo "   2. Restart this script"
    echo ""
    read -p "Continue without RAG? (Y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        exit 1
    fi
else
    # Check if Qdrant is reachable
    if curl -s --connect-timeout 3 "$QDRANT_URL/health" > /dev/null 2>&1; then
        echo "✅ Qdrant is running at $QDRANT_URL"

        # Check if collections are initialized
        COLLECTIONS=$(curl -s "$QDRANT_URL/collections" 2>/dev/null | grep -o '"name":"db_schema"' | wc -l || echo "0")

        if [ "$COLLECTIONS" -eq "0" ]; then
            echo "⚠️  RAG collections not initialized"
            read -p "Initialize RAG collections now? (Y/n): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Nn]$ ]]; then
                echo "📚 Initializing RAG collections..."
                ./scripts/initialize_rag.sh || echo "⚠️  Failed to initialize RAG, continuing anyway..."
            fi
        else
            echo "✅ RAG collections initialized"
        fi
    else
        echo "⚠️  Qdrant not reachable at $QDRANT_URL"
        echo "   RAG features will be disabled"
        echo "   To fix: docker start qdrant  (or run ./scripts/setup_qdrant.sh)"
        echo ""
        read -p "Continue without RAG? (Y/n): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Nn]$ ]]; then
            exit 1
        fi
    fi
fi

# Start the application with uvicorn to handle relative imports properly
echo ""
echo "✅ Starting Query Bot AI application..."
echo "📍 API will be available at: http://localhost:8000"
echo "📖 API docs at: http://localhost:8000/docs"
if [ ! -z "$QDRANT_URL" ]; then
    echo "🧠 RAG dashboard at: $QDRANT_URL/dashboard"
fi
echo ""
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload