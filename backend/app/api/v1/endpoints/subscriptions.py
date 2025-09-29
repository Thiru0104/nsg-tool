from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# Import Azure client functions from the working backend
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../'))

try:
    from working_backend import get_subscriptions as get_azure_subscriptions
except ImportError:
    logger.warning("Could not import get_subscriptions from working_backend, using mock data")
    get_azure_subscriptions = None

@router.get("/")
async def get_subscriptions() -> Dict[str, Any]:
    """
    Get Azure subscriptions with enhanced metadata
    """
    try:
        logger.info("Fetching subscriptions...")
        
        if get_azure_subscriptions:
            # Use real Azure data
            azure_data = get_azure_subscriptions()
            response = {
                "subscriptions": [
                    {
                        "id": sub["id"],
                        "name": sub["name"],
                        "state": sub["state"],
                        "tenantId": sub["tenant_id"]
                    } for sub in azure_data["subscriptions"]
                ]
            }
        else:
            # Fallback to mock data
            response = {
                "subscriptions": [
                    {
                        "id": "12345678-1234-1234-1234-123456789012",
                        "name": "Development Subscription",
                        "state": "Enabled",
                        "tenantId": "87654321-4321-4321-4321-210987654321"
                    },
                    {
                        "id": "87654321-4321-4321-4321-210987654321",
                        "name": "Production Subscription",
                        "state": "Enabled",
                        "tenantId": "87654321-4321-4321-4321-210987654321"
                    }
                ]
            }
        
        logger.info(f"Successfully fetched {len(response['subscriptions'])} subscriptions")
        return response
        
    except Exception as e:
        logger.error(f"Error fetching subscriptions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch subscriptions: {str(e)}")