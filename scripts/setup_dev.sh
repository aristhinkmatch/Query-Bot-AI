#!/bin/bash
# Development environment setup script

echo "🚀 Setting up Agentic AI Query Platform development environment..."

# Check if running on Ubuntu/Debian
if ! command -v apt &> /dev/null; then
    echo "❌ This script is designed for Ubuntu/Debian systems"
    exit 1
fi

# Check if running as root or with sudo
if [[ $EUID -eq 0 ]]; then
    echo "❌ Do not run this script as root. Use sudo only for apt commands."
    exit 1
fi

echo "📦 Installing system dependencies..."
sudo apt update
sudo apt install -y python3.12-venv python3-pip

echo "🐍 Creating virtual environment..."
python3 -m venv venv

echo "🔧 Activating virtual environment and installing Python packages..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "🗄️ Setting up database..."
# Check if PostgreSQL is available
if command -v psql &> /dev/null; then
    echo "PostgreSQL found. Creating database..."
    sudo -u postgres createdb querybot 2>/dev/null || echo "Database may already exist"
else
    echo "⚠️  PostgreSQL not found. Using SQLite for development."
    export DATABASE_URL="sqlite:///./querybot.db"
fi

echo "🧪 Running initial quality checks..."
python scripts/check_quality.py

echo "✅ Development environment setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Copy .env.example to .env and configure your settings"
echo "2. Run 'source venv/bin/activate' to activate the virtual environment"
echo "3. Run 'python scripts/run_tests.py' to run tests"
echo "4. Run 'python src/main.py' to start the application"
echo ""
echo "📖 See README.md and STATUS.md for more information"