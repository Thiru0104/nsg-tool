from fastapi import APIRouter
from app.api.v1.endpoints import (
    nsgs,
    agents,
    dashboard,
    subscriptions
)

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(subscriptions.router, prefix="/subscriptions", tags=["Subscriptions"])
api_router.include_router(nsgs.router, prefix="/nsgs", tags=["Network Security Groups"])
api_router.include_router(agents.router, prefix="/agents", tags=["AI Agents"])
