@echo off
REM 🔥 Meme Coin Scanner - One-Click Starter for Windows

echo 🔥 Meme Coin Scanner - Starting...
echo ==================================

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Python not found. Download from https://python.org
    pause
    exit /b 1
)

if not exist ".venv" (
    echo 📦 Setting up environment...
    python -m venv .venv
    .venv\Scripts\pip install -q fastapi uvicorn httpx apscheduler jinja2 aiosqlite
    echo ✅ Dependencies installed
)

echo 🚀 Starting server on http://localhost:8888
echo.
echo    Open your browser and go to:
echo    👉 http://localhost:8888
echo.
echo    Press Ctrl+C to stop
echo ==================================

.venv\Scripts\python main.py
pause
