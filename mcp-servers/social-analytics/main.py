"""
Social Analytics MCP Server

FastAPI-based MCP server that provides Instagram and Facebook insights
by calling the Bang API (https://bang.elikona.it/api).

This server exposes social analytics capabilities as MCP tools that agents
can use to retrieve metrics, insights, and content from social media platforms.
"""
import logging
from typing import Dict, Any, Optional, List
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
    title="Social Analytics MCP Server",
    description="MCP server for Instagram and Facebook insights via Bang API",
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
# Tool Request Models
# ==========================================

class GetInstagramInsightsRequest(BaseModel):
    """Request model for Instagram insights tool."""
    metric: str = Field(..., description="Metric to retrieve (e.g., 'reach', 'impressions', 'engagement')")
    profile_id: Optional[str] = Field(None, description="Profile ID filter")
    date_range: Optional[str] = Field(None, description="Date range (e.g., 'last_7_days', 'last_30_days')")
    group_by: Optional[str] = Field(None, description="Grouping (e.g., 'day', 'week', 'month')")
    aggregation: Optional[str] = Field(None, description="Aggregation method (e.g., 'sum', 'avg', 'max', 'min')")


class GetFacebookInsightsRequest(BaseModel):
    """Request model for Facebook insights tool."""
    metric: str = Field(..., description="Metric to retrieve (e.g., 'page_impressions', 'page_engaged_users')")
    profile_id: Optional[str] = Field(None, description="Profile ID filter")
    date_range: Optional[str] = Field(None, description="Date range (e.g., 'last_7_days', 'last_30_days')")
    group_by: Optional[str] = Field(None, description="Grouping (e.g., 'day', 'week', 'month')")
    aggregation: Optional[str] = Field(None, description="Aggregation method (e.g., 'sum', 'avg', 'max', 'min')")


class GetProfileRequest(BaseModel):
    """Request model for profile retrieval."""
    profile_id: str = Field(..., description="Profile ID to retrieve")
    include_insights: bool = Field(False, description="Include insights in response")


class GetFeedRequest(BaseModel):
    """Request model for feed retrieval."""
    profile_id: Optional[str] = Field(None, description="Profile ID filter")
    date_range: Optional[str] = Field(None, description="Date range filter")
    limit: int = Field(50, description="Maximum number of posts to return", ge=1, le=100)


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
        "version": "1.0.0"
    }


@app.get("/tools")
async def list_tools():
    """
    List available MCP tools.

    This endpoint returns metadata about all tools provided by this MCP server.
    Agents can use this to discover what capabilities are available.
    """
    return {
        "tools": [
            {
                "name": "get_instagram_insights",
                "description": "Get Instagram insights and metrics from Bang API",
                "parameters": {
                    "metric": {"type": "string", "required": True, "description": "Metric name (e.g., 'reach', 'impressions')"},
                    "profile_id": {"type": "string", "required": False, "description": "Profile ID filter"},
                    "date_range": {"type": "string", "required": False, "description": "Date range (e.g., 'last_30_days')"},
                    "group_by": {"type": "string", "required": False, "description": "Grouping (e.g., 'day', 'week')"},
                    "aggregation": {"type": "string", "required": False, "description": "Aggregation (e.g., 'sum', 'avg')"}
                }
            },
            {
                "name": "get_facebook_insights",
                "description": "Get Facebook insights and metrics from Bang API",
                "parameters": {
                    "metric": {"type": "string", "required": True, "description": "Metric name (e.g., 'page_impressions')"},
                    "profile_id": {"type": "string", "required": False, "description": "Profile ID filter"},
                    "date_range": {"type": "string", "required": False, "description": "Date range (e.g., 'last_30_days')"},
                    "group_by": {"type": "string", "required": False, "description": "Grouping (e.g., 'day', 'week')"},
                    "aggregation": {"type": "string", "required": False, "description": "Aggregation (e.g., 'sum', 'avg')"}
                }
            },
            {
                "name": "list_profiles",
                "description": "List all cached social media profiles",
                "parameters": {}
            },
            {
                "name": "get_profile",
                "description": "Get detailed information about a specific profile",
                "parameters": {
                    "profile_id": {"type": "string", "required": True, "description": "Profile ID"},
                    "include_insights": {"type": "boolean", "required": False, "description": "Include insights"}
                }
            },
            {
                "name": "get_instagram_feed",
                "description": "Get Instagram feed posts",
                "parameters": {
                    "profile_id": {"type": "string", "required": False, "description": "Profile ID filter"},
                    "date_range": {"type": "string", "required": False, "description": "Date range filter"},
                    "limit": {"type": "integer", "required": False, "description": "Max posts (1-100)"}
                }
            },
            {
                "name": "get_facebook_feed",
                "description": "Get Facebook feed posts",
                "parameters": {
                    "profile_id": {"type": "string", "required": False, "description": "Profile ID filter"},
                    "date_range": {"type": "string", "required": False, "description": "Date range filter"},
                    "limit": {"type": "integer", "required": False, "description": "Max posts (1-100)"}
                }
            }
        ]
    }


# ==========================================
# MCP Tool Endpoints
# ==========================================

@app.post("/tools/get_instagram_insights")
async def get_instagram_insights(request: GetInstagramInsightsRequest) -> Dict[str, Any]:
    """
    Get Instagram insights from Bang API.

    This tool retrieves Instagram metrics with optional filtering, grouping, and aggregation.
    """
    try:
        logger.info(f"Tool call: get_instagram_insights - metric={request.metric}")

        result = await bang_client.get_instagram_insights(
            metric=request.metric,
            profile_id=request.profile_id,
            date_range=request.date_range,
            group_by=request.group_by,
            aggregation=request.aggregation
        )

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in get_instagram_insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_facebook_insights")
async def get_facebook_insights(request: GetFacebookInsightsRequest) -> Dict[str, Any]:
    """
    Get Facebook insights from Bang API.

    This tool retrieves Facebook metrics with optional filtering, grouping, and aggregation.
    """
    try:
        logger.info(f"Tool call: get_facebook_insights - metric={request.metric}")

        result = await bang_client.get_facebook_insights(
            metric=request.metric,
            profile_id=request.profile_id,
            date_range=request.date_range,
            group_by=request.group_by,
            aggregation=request.aggregation
        )

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in get_facebook_insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tools/list_profiles")
async def list_profiles() -> Dict[str, Any]:
    """
    List all cached social media profiles.

    This tool retrieves all available profiles from Bang API.
    """
    try:
        logger.info("Tool call: list_profiles")

        result = await bang_client.list_profiles()

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in list_profiles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_profile")
async def get_profile(request: GetProfileRequest) -> Dict[str, Any]:
    """
    Get detailed information about a specific profile.

    This tool retrieves profile details with optional insights.
    """
    try:
        logger.info(f"Tool call: get_profile - profile_id={request.profile_id}")

        result = await bang_client.get_profile(
            profile_id=request.profile_id,
            include_insights=request.include_insights
        )

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in get_profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_instagram_feed")
async def get_instagram_feed(request: GetFeedRequest) -> Dict[str, Any]:
    """
    Get Instagram feed posts.

    This tool retrieves Instagram feed content with optional filtering.
    """
    try:
        logger.info("Tool call: get_instagram_feed")

        result = await bang_client.get_instagram_feed(
            profile_id=request.profile_id,
            date_range=request.date_range,
            limit=request.limit
        )

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in get_instagram_feed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_facebook_feed")
async def get_facebook_feed(request: GetFeedRequest) -> Dict[str, Any]:
    """
    Get Facebook feed posts.

    This tool retrieves Facebook feed content with optional filtering.
    """
    try:
        logger.info("Tool call: get_facebook_feed")

        result = await bang_client.get_facebook_feed(
            profile_id=request.profile_id,
            date_range=request.date_range,
            limit=request.limit
        )

        return {
            "success": True,
            "data": result
        }

    except Exception as e:
        logger.error(f"Error in get_facebook_feed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Startup & Lifecycle
# ==========================================

@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("Social Analytics MCP Server starting...")

    # Check Bang API connectivity
    if await bang_client.health_check():
        logger.info("✓ Bang API connection established")
    else:
        logger.warning("⚠ Bang API connection failed - server will start but tools may not work")

    logger.info(f"MCP Server running on {settings.MCP_SERVER_HOST}:{settings.MCP_SERVER_PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("Social Analytics MCP Server shutting down...")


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
