# Neturra Complete Local Development Script
# This script starts both backend and frontend locally

Write-Host "Starting Neturra Platform Locally..." -ForegroundColor Green
Write-Host "This will start: Backend (FastAPI) + Frontend (React) + Database Services" -ForegroundColor Cyan

# Check if Docker is running
try {
    docker ps > $null 2>&1
    Write-Host "Docker is running" -ForegroundColor Green
} catch {
    Write-Host "Docker is not running. Please start Docker Desktop first." -ForegroundColor Red
    exit 1
}

# Start database services
Write-Host "Starting database services (PostgreSQL + Redis)..." -ForegroundColor Yellow
docker-compose up postgres redis -d

# Wait for database services to be ready
Write-Host "Waiting for database services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Check if database services are running
$postgresRunning = docker ps --filter "name=nsg-tool-01-postgres" --format "table {{.Names}}" | Select-String "postgres"
$redisRunning = docker ps --filter "name=nsg-tool-01-redis" --format "table {{.Names}}" | Select-String "redis"

if (-not $postgresRunning -or -not $redisRunning) {
    Write-Host "Database services failed to start. Please check Docker logs." -ForegroundColor Red
    exit 1
}

Write-Host "Database services are running" -ForegroundColor Green

# Function to start backend
function Start-Backend {
    Write-Host "Starting Backend..." -ForegroundColor Yellow
    
    # Check if Python is available
    try {
        $pythonVersion = py --version
        Write-Host "Python found: $pythonVersion" -ForegroundColor Green
    } catch {
        Write-Host "Python not found. Please install Python 3.11+ and try again." -ForegroundColor Red
        return $false
    }

    # Check if virtual environment exists
    if (-not (Test-Path "backend/venv")) {
        Write-Host "Creating virtual environment..." -ForegroundColor Yellow
        py -m venv backend/venv
    }

    # Activate virtual environment
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & "backend/venv/Scripts/Activate.ps1"

    # Install dependencies if needed
    if (-not (Test-Path "backend/venv/Lib/site-packages/fastapi")) {
        Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
        py -m pip install --upgrade pip
        py -m pip install -r backend/requirements-minimal.txt
    }

    # Set environment variables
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

    # Change to backend directory and start
    Set-Location backend
    Write-Host "Starting FastAPI server on http://localhost:8007" -ForegroundColor Green
    Write-Host "API Documentation: http://localhost:8007/docs" -ForegroundColor Cyan
    
    # Start backend in background
    Start-Process -FilePath "py" -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8007", "--reload" -WindowStyle Hidden
    
    # Wait for backend to start
    Start-Sleep -Seconds 5
    
    # Test backend health
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8007/health" -TimeoutSec 10
        if ($response.StatusCode -eq 200) {
            Write-Host "Backend is running successfully" -ForegroundColor Green
            return $true
        }
    } catch {
        Write-Host "Backend health check failed. Backend may still be starting..." -ForegroundColor Yellow
    }
    
    return $true
}

# Function to start frontend
function Start-Frontend {
    Write-Host "Starting Frontend..." -ForegroundColor Yellow
    
    # Check if Node.js is available
    try {
        $nodeVersion = node --version
        Write-Host "Node.js found: $nodeVersion" -ForegroundColor Green
    } catch {
        Write-Host "Node.js not found. Please install Node.js 18+ and try again." -ForegroundColor Red
        return $false
    }

    # Check if npm is available
    try {
        $npmVersion = npm --version
        Write-Host "npm found: $npmVersion" -ForegroundColor Green
    } catch {
        Write-Host "npm not found. Please install npm and try again." -ForegroundColor Red
        return $false
    }

    # Change to frontend directory
    Set-Location frontend

    # Check if node_modules exists
    if (-not (Test-Path "node_modules")) {
        Write-Host "Installing npm dependencies..." -ForegroundColor Yellow
        npm install --legacy-peer-deps
    }

    # Set environment variables
    $env:REACT_APP_API_URL = "http://localhost:8007"
    $env:REACT_APP_WS_URL = "ws://localhost:8007/ws"
    $env:NODE_ENV = "development"

    Write-Host "Environment variables set" -ForegroundColor Green
    Write-Host "API URL: $env:REACT_APP_API_URL" -ForegroundColor Cyan
    Write-Host "WebSocket URL: $env:REACT_APP_WS_URL" -ForegroundColor Cyan

    Write-Host "Starting React development server on http://localhost:3000" -ForegroundColor Green
    
    # Start frontend in background
    Start-Process -FilePath "npm" -ArgumentList "start" -WindowStyle Hidden
    
    # Wait for frontend to start
    Start-Sleep -Seconds 10
    
    # Test frontend
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 10
        if ($response.StatusCode -eq 200) {
            Write-Host "Frontend is running successfully" -ForegroundColor Green
            return $true
        }
    } catch {
        Write-Host "Frontend health check failed. Frontend may still be starting..." -ForegroundColor Yellow
    }
    
    return $true
}

# Start services
$backendStarted = Start-Backend
if (-not $backendStarted) {
    Write-Host "Failed to start backend. Exiting." -ForegroundColor Red
    exit 1
}

# Go back to root directory
Set-Location ..

$frontendStarted = Start-Frontend
if (-not $frontendStarted) {
    Write-Host "Failed to start frontend. Backend is still running." -ForegroundColor Yellow
}

# Display final status
Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "Neturra Platform is starting..." -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Access Points:" -ForegroundColor Cyan
Write-Host "  Backend API: http://localhost:8007" -ForegroundColor White
Write-Host "  API Docs:    http://localhost:8007/docs" -ForegroundColor White
Write-Host "  Frontend:    http://localhost:3000" -ForegroundColor White
Write-Host "  Database:    localhost:5432" -ForegroundColor White
Write-Host "  Redis:       localhost:6379" -ForegroundColor White
Write-Host ""
Write-Host "Services Status:" -ForegroundColor Cyan
Write-Host "  PostgreSQL:  Running in Docker" -ForegroundColor Green
Write-Host "  Redis:       Running in Docker" -ForegroundColor Green
Write-Host "  Backend:     Starting..." -ForegroundColor Yellow
Write-Host "  Frontend:    Starting..." -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Yellow
Write-Host ""

# Keep script running
try {
    while ($true) {
        Start-Sleep -Seconds 30
    }
} catch {
    Write-Host "Stopping services..." -ForegroundColor Yellow
    # Cleanup can be added here if needed
}

