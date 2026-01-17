"""
HTTP Server Wrapper for Social Analytics MCP Server

This module provides an HTTP/REST interface for the MCP tools, enabling
backward compatibility with existing server-to-server communication patterns.

The server exposes:
- GET /health - Health check endpoint
- GET /tools - Tool discovery endpoint (MCP-compatible format)
- POST /tools/{tool_name} - Tool execution endpoints

Run with: python http_server.py
Or: uvicorn http_server:app --host 0.0.0.0 --port 8001
"""
import logging
import json
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import settings
from bang_client import BangAPIClient

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.MCP_SERVER_DEBUG else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Social Analytics MCP Server (HTTP Mode)",
    description="HTTP interface for the Social Analytics MCP server",
    version="1.0.0",
    debug=settings.MCP_SERVER_DEBUG
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Bang API client
bang_client = BangAPIClient()


# ==========================================
# Request Models
# ==========================================

class GetInsightsRequest(BaseModel):
    """Request model for insights tools."""
    metric: str = Field(..., description="Metric to retrieve")
    profile_id: Optional[str] = Field(None, description="Profile ID filter")
    date_range: Optional[str] = Field(None, description="Date range filter")
    group_by: Optional[str] = Field(None, description="Grouping option")
    aggregation: Optional[str] = Field(None, description="Aggregation method")


class GetFeedRequest(BaseModel):
    """Request model for feed tools."""
    profile_id: Optional[str] = Field(None, description="Profile ID filter")
    date_range: Optional[str] = Field(None, description="Date range filter")
    limit: int = Field(50, description="Maximum posts to return", ge=1, le=100)


class GetProfileRequest(BaseModel):
    """Request model for profile retrieval."""
    profile_id: str = Field(..., description="Profile ID to retrieve")
    include_insights: bool = Field(False, description="Include insights in response")


# ==========================================
# Health & Discovery Endpoints
# ==========================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    bang_healthy = await bang_client.health_check()

    return {
        "status": "healthy" if bang_healthy else "degraded",
        "bang_api": "connected" if bang_healthy else "disconnected",
        "version": "1.0.0",
        "mode": "http"
    }


@app.get("/tools")
async def list_tools():
    """
    List available MCP tools.

    Returns metadata about all tools in a format compatible with the
    MCP client in the backend.
    """
    return {
        "tools": [
            {
                "name": "get_instagram_insights",
                "description": "Get Instagram insights and metrics from Bang API. Retrieves Instagram analytics data with optional filtering, grouping, and aggregation.",
                "parameters": {
                    "metric": {"type": "string", "required": True, "description": "Metric to retrieve (e.g., 'reach', 'impressions', 'engagement', 'followers', 'profile_views')"},
                    "profile_id": {"type": "string", "required": False, "description": "Optional profile ID to filter results for a specific account"},
                    "date_range": {"type": "string", "required": False, "description": "Optional date range filter (e.g., 'last_7_days', 'last_30_days', 'last_90_days')"},
                    "group_by": {"type": "string", "required": False, "description": "Optional grouping for time series data (e.g., 'day', 'week', 'month')"},
                    "aggregation": {"type": "string", "required": False, "description": "Optional aggregation method (e.g., 'sum', 'avg', 'max', 'min')"}
                }
            },
            {
                "name": "get_instagram_feed",
                "description": "Get Instagram feed posts from Bang API. Retrieves recent Instagram posts with their metadata and engagement metrics.",
                "parameters": {
                    "profile_id": {"type": "string", "required": False, "description": "Optional profile ID to filter posts for a specific account"},
                    "date_range": {"type": "string", "required": False, "description": "Optional date range filter (e.g., 'last_7_days', 'last_30_days')"},
                    "limit": {"type": "integer", "required": False, "description": "Maximum number of posts to return (1-100, default: 50)"}
                }
            },
            {
                "name": "get_facebook_insights",
                "description": "Get Facebook insights and metrics from Bang API. Retrieves Facebook Page analytics data with optional filtering, grouping, and aggregation.",
                "parameters": {
                    "metric": {"type": "string", "required": True, "description": "Metric to retrieve (e.g., 'page_impressions', 'page_engaged_users', 'page_fans', 'page_views')"},
                    "profile_id": {"type": "string", "required": False, "description": "Optional profile ID to filter results for a specific page"},
                    "date_range": {"type": "string", "required": False, "description": "Optional date range filter (e.g., 'last_7_days', 'last_30_days', 'last_90_days')"},
                    "group_by": {"type": "string", "required": False, "description": "Optional grouping for time series data (e.g., 'day', 'week', 'month')"},
                    "aggregation": {"type": "string", "required": False, "description": "Optional aggregation method (e.g., 'sum', 'avg', 'max', 'min')"}
                }
            },
            {
                "name": "get_facebook_feed",
                "description": "Get Facebook feed posts from Bang API. Retrieves recent Facebook posts with their metadata and engagement metrics.",
                "parameters": {
                    "profile_id": {"type": "string", "required": False, "description": "Optional profile ID to filter posts for a specific page"},
                    "date_range": {"type": "string", "required": False, "description": "Optional date range filter (e.g., 'last_7_days', 'last_30_days')"},
                    "limit": {"type": "integer", "required": False, "description": "Maximum number of posts to return (1-100, default: 50)"}
                }
            },
            {
                "name": "list_profiles",
                "description": "List all cached social media profiles. Retrieves all available Instagram and Facebook profiles from the Bang API cache.",
                "parameters": {}
            },
            {
                "name": "get_profile",
                "description": "Get detailed information about a specific social media profile including metadata and optionally recent insights.",
                "parameters": {
                    "profile_id": {"type": "string", "required": True, "description": "The unique identifier for the profile to retrieve"},
                    "include_insights": {"type": "boolean", "required": False, "description": "Whether to include recent insights data (default: False)"}
                }
            }
        ]
    }


# ==========================================
# Tool Execution Endpoints
# ==========================================

@app.post("/tools/get_instagram_insights")
async def get_instagram_insights(request: GetInsightsRequest) -> Dict[str, Any]:
    """Execute get_instagram_insights tool."""
    try:
        logger.info(f"HTTP tool call: get_instagram_insights - metric={request.metric}")

        result = await bang_client.get_instagram_insights(
            metric=request.metric,
            profile_id=request.profile_id,
            date_range=request.date_range,
            group_by=request.group_by,
            aggregation=request.aggregation
        )

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Error in get_instagram_insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_instagram_feed")
async def get_instagram_feed(request: GetFeedRequest) -> Dict[str, Any]:
    """Execute get_instagram_feed tool."""
    try:
        logger.info(f"HTTP tool call: get_instagram_feed - limit={request.limit}")

        result = await bang_client.get_instagram_feed(
            profile_id=request.profile_id,
            date_range=request.date_range,
            limit=request.limit
        )

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Error in get_instagram_feed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_facebook_insights")
async def get_facebook_insights(request: GetInsightsRequest) -> Dict[str, Any]:
    """Execute get_facebook_insights tool."""
    try:
        logger.info(f"HTTP tool call: get_facebook_insights - metric={request.metric}")

        result = await bang_client.get_facebook_insights(
            metric=request.metric,
            profile_id=request.profile_id,
            date_range=request.date_range,
            group_by=request.group_by,
            aggregation=request.aggregation
        )

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Error in get_facebook_insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_facebook_feed")
async def get_facebook_feed(request: GetFeedRequest) -> Dict[str, Any]:
    """Execute get_facebook_feed tool."""
    try:
        logger.info(f"HTTP tool call: get_facebook_feed - limit={request.limit}")

        result = await bang_client.get_facebook_feed(
            profile_id=request.profile_id,
            date_range=request.date_range,
            limit=request.limit
        )

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Error in get_facebook_feed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tools/list_profiles")
@app.post("/tools/list_profiles")
async def list_profiles() -> Dict[str, Any]:
    """Execute list_profiles tool."""
    try:
        logger.info("HTTP tool call: list_profiles")

        result = await bang_client.list_profiles()

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Error in list_profiles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_profile")
async def get_profile(request: GetProfileRequest) -> Dict[str, Any]:
    """Execute get_profile tool."""
    try:
        logger.info(f"HTTP tool call: get_profile - profile_id={request.profile_id}")

        result = await bang_client.get_profile(
            profile_id=request.profile_id,
            include_insights=request.include_insights
        )

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Error in get_profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Startup & Lifecycle
# ==========================================

@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("Social Analytics MCP Server (HTTP mode) starting...")

    # Check Bang API connectivity
    if await bang_client.health_check():
        logger.info("Bang API connection established")
    else:
        logger.warning("Bang API connection failed - server will start but tools may not work")

    logger.info(f"HTTP Server running on {settings.MCP_SERVER_HOST}:{settings.MCP_SERVER_PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("Social Analytics MCP Server (HTTP mode) shutting down...")


# ==========================================
# Run Server
# ==========================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.MCP_SERVER_HOST,
        port=settings.MCP_SERVER_PORT,
        log_level="info" if settings.MCP_SERVER_DEBUG else "warning"
    )
