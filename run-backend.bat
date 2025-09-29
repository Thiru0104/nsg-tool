@echo off
echo 🚀 Starting Neturra Backend Locally...

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.11+ and try again.
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "backend\venv" (
    echo 📦 Creating virtual environment...
    python -m venv backend\venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call backend\venv\Scripts\activate.bat

REM Install dependencies
echo Installing Python dependencies...
python -m pip install --upgrade pip
python -m pip install -r backend\requirements-minimal.txt

REM Set environment variables
set DATABASE_URL=postgresql+asyncpg://neturra:neturra123@localhost:5432/neturra
set REDIS_URL=redis://localhost:6379
set AZURE_TENANT_ID=64b85bc1-b5cf-4169-9b23-8addcc72c198
set AZURE_CLIENT_ID=b1ea4ce4-a960-4141-ba48-a5480b05edd9
set AZURE_CLIENT_SECRET=hkt8Q~C_Tf-.0e8vx-8_fdSNCucX1t~ZHtuXDdAC
set AZURE_SUBSCRIPTION_ID=0a519345-d9f4-400c-a3b4-e8379de6638e
set AZURE_KEY_VAULT_URL=https://thiruaihub7026667835.vault.azure.net/
set SECRET_KEY=neturra-super-secret-key-2024-change-in-production
set SESSION_SECRET=neturra-session-secret-2024
set JWT_SECRET=neturra-jwt-secret-2024
set ENVIRONMENT=development
set DEBUG=true

echo ✅ Environment variables set

REM Change to backend directory
cd backend

echo 🌐 Starting FastAPI server on http://localhost:8007
echo 📖 API Documentation: http://localhost:8007/docs
echo 🔄 Press Ctrl+C to stop the server

REM Start the FastAPI server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8007 --reload
