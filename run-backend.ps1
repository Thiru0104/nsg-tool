# Neturra Backend Local Development Script
# This script helps you run the backend locally while using Docker for databases

Write-Host "Starting Neturra Backend Locally..." -ForegroundColor Green

# Check if Python is available
try {
    $pythonVersion = py --version
    Write-Host "Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "Python not found. Please install Python 3.11+ and try again." -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists
if (-not (Test-Path "backend/venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    py -m venv backend/venv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "backend/venv/Scripts/Activate.ps1"

# Install dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
py -m pip install --upgrade pip
py -m pip install -r backend/requirements-minimal.txt

# Check if database services are running
Write-Host "Checking database services..." -ForegroundColor Yellow
$postgresRunning = docker ps --filter "name=nsg-tool-01-postgres" --format "table {{.Names}}" | Select-String "postgres"
$redisRunning = docker ps --filter "name=nsg-tool-01-redis" --format "table {{.Names}}" | Select-String "redis"

if (-not $postgresRunning -or -not $redisRunning) {
    Write-Host "Database services not running. Starting them..." -ForegroundColor Yellow
    docker-compose up postgres redis -d
    Start-Sleep -Seconds 5
}

# Set environment variables for local development
$env:DATABASE_URL = "postgresql+asyncpg://neturra:neturra123@localhost:5432/neturra"
$env:REDIS_URL = "redis://localhost:6379"
$env:AZURE_TENANT_ID = "64b85bc1-b5cf-4169-9b23-8addcc72c198"
$env:AZURE_CLIENT_ID = "b1ea4ce4-a960-4141-ba48-a5480b05edd9"
$env:AZURE_CLIENT_SECRET = "hkt8Q~C_Tf-.0e8vx-8_fdSNCucX1t~ZHtuXDdAC"
$env:AZURE_SUBSCRIPTION_ID = "0a519345-d9f4-400c-a3b4-e8379de6638e"
$env:AZURE_KEY_VAULT_URL = "https://thiruaihub7026667835.vault.azure.net/"
$env:SECRET_KEY = "neturra-super-secret-key-2024-change-in-production"
$env:SESSION_SECRET = "neturra-session-secret-2024"
$env:JWT_SECRET = "neturra-jwt-secret-2024"
$env:ENVIRONMENT = "development"
$env:DEBUG = "true"

Write-Host "Environment variables set" -ForegroundColor Green

# Change to backend directory
Set-Location backend

Write-Host "Starting FastAPI server on http://localhost:8007" -ForegroundColor Green
Write-Host "API Documentation: http://localhost:8007/docs" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow

# Start the FastAPI server
py -m uvicorn app.main:app --host 0.0.0.0 --port 8007 --reload
