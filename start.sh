#!/bin/bash
# 🔥 Meme Coin Scanner - One-Click Starter
# Works on Mac / Linux / WSL

set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "🔥 Meme Coin Scanner - Starting..."
echo "=================================="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Please install Python 3.10+ first."
    echo "   Mac: brew install python3"
    echo "   Ubuntu: sudo apt install python3 python3-venv"
    exit 1
fi

# Create venv if not exists
if [ ! -d ".venv" ]; then
    echo "📦 Setting up environment..."
    python3 -m venv .venv
    .venv/bin/pip install -q fastapi uvicorn httpx apscheduler jinja2 aiosqlite
    echo "✅ Dependencies installed"
fi

# Start server
echo "🚀 Starting server on http://localhost:8888"
echo ""
echo "   Open your browser and go to:"
echo "   👉 http://localhost:8888"
echo ""
echo "   Press Ctrl+C to stop"
echo "=================================="

.venv/bin/python main.py
