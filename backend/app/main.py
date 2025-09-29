from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import uvicorn
import logging
import time
from typing import Dict, Any

from app.api.v1.api import api_router
from app.core.database import init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Neturra - Azure NSG/ASG Management Platform",
    description="Enterprise-grade Azure Network Security Group and Application Security Group management platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:4004", "http://localhost:8007", "http://localhost:9011"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix="/api/v1")

# Startup event to initialize database
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    await init_db()

# Health check endpoint
@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0",
        "environment": "development"
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to Neturra - Azure NSG/ASG Management Platform",
        "version": "1.0.0",
        "docs": "/docs"
    }

# Simple HTML frontend endpoint
@app.get("/app", response_class=HTMLResponse)
async def frontend():
    """Simple HTML frontend for testing"""
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Neturra - Azure NSG/ASG Management Platform</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .container {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 3rem;
            text-align: center;
            max-width: 800px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        h1 {
            font-size: 3rem;
            margin-bottom: 1rem;
            background: linear-gradient(45deg, #60a5fa, #a78bfa);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .subtitle {
            font-size: 1.25rem;
            margin-bottom: 2rem;
            color: #d1d5db;
        }
        
        .status-card {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .status-indicator {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
            margin-top: 1rem;
        }
        
        .status-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        .status-loading { background-color: #f59e0b; }
        .status-connected { background-color: #10b981; animation: none; }
        .status-error { background-color: #ef4444; animation: none; }
        
        .features {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-top: 2rem;
        }
        
        .feature-card {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 1.5rem;
            border: 1px solid rgba(255, 255, 255, 0.1);
            transition: transform 0.3s ease;
        }
        
        .feature-card:hover {
            transform: translateY(-5px);
        }
        
        .feature-icon {
            font-size: 2rem;
            margin-bottom: 1rem;
        }
        
        .api-links {
            margin-top: 2rem;
            display: flex;
            gap: 1rem;
            justify-content: center;
            flex-wrap: wrap;
        }
        
        .api-link {
            background: linear-gradient(45deg, #3b82f6, #1d4ed8);
            color: white;
            text-decoration: none;
            padding: 0.75rem 1.5rem;
            border-radius: 8px;
            transition: transform 0.2s ease;
        }
        
        .api-link:hover {
            transform: scale(1.05);
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Neturra</h1>
        <p class="subtitle">Azure NSG/ASG Management Platform</p>
        
        <div class="status-card">
            <h2>Backend Status</h2>
            <div class="status-indicator">
                <div id="statusDot" class="status-dot status-loading"></div>
                <span id="statusText">Checking backend connection...</span>
            </div>
        </div>
        
        <div class="features">
            <div class="feature-card">
                <div class="feature-icon">🛡️</div>
                <h3>NSG Management</h3>
                <p>Manage Network Security Groups with ease</p>
            </div>
            <div class="feature-card">
                <div class="feature-icon">🔒</div>
                <h3>ASG Management</h3>
                <p>Control Application Security Groups</p>
            </div>
            <div class="feature-card">
                <div class="feature-icon">📊</div>
                <h3>Traffic Analysis</h3>
                <p>Monitor and analyze network traffic</p>
            </div>
            <div class="feature-card">
                <div class="feature-icon">🤖</div>
                <h3>AI Agents</h3>
                <p>Intelligent automation and remediation</p>
            </div>
        </div>
        
        <div class="api-links">
            <a href="/docs" class="api-link" target="_blank">API Documentation</a>
            <a href="/health" class="api-link" target="_blank">Health Check</a>
            <a href="/api/info" class="api-link" target="_blank">API Info</a>
        </div>
    </div>

    <script>
        // Check backend status
        async function checkBackendStatus() {
            const statusDot = document.getElementById('statusDot');
            const statusText = document.getElementById('statusText');
            
            try {
                const response = await fetch('/health');
                if (response.ok) {
                    statusDot.className = 'status-dot status-connected';
                    statusText.textContent = 'Backend connected successfully!';
                } else {
                    statusDot.className = 'status-dot status-error';
                    statusText.textContent = 'Backend connection failed';
                }
            } catch (error) {
                statusDot.className = 'status-dot status-error';
                statusText.textContent = 'Backend connection failed';
            }
        }
        
        // Check status on page load
        checkBackendStatus();
        
        // Check status every 30 seconds
        setInterval(checkBackendStatus, 30000);
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)

# API info endpoint
@app.get("/api/info")
async def api_info():
    """API information endpoint"""
    return {
        "name": "Neturra API",
        "version": "1.0.0",
        "description": "Azure NSG/ASG Management Platform with AI Agents",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "api_info": "/api/info",
            "frontend": "/app",
            "nsgs": "/api/v1/nsgs",
            "agents": "/api/v1/agents",
            "agent_models": "/api/v1/agents/models",
            "remediation_plans": "/api/v1/agents/remediation-plans"
        },
        "features": [
            "AI Agent Management",
            "NSG Analysis & Remediation",
            "Multiple AI Model Support",
            "Real-time Agent Monitoring",
            "Automated Remediation Plans"
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9010)
