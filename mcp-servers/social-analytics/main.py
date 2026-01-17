"""
Social Analytics MCP Server

MCP-compliant server that provides Instagram and Facebook insights
by calling the Bang API (https://bang.elikona.it/api).

This server follows the Model Context Protocol (MCP) standard and can run:
- In STDIO mode for direct integration with Claude Desktop
- In HTTP mode (via http_server.py) for server-to-server communication

Tools are defined using the FastMCP framework with @mcp.tool() decorators.
"""
import logging
import json
from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from config import settings
from bang_client import BangAPIClient

# Configure logging to stderr (required for STDIO mode)
logging.basicConfig(
    level=logging.INFO if settings.MCP_SERVER_DEBUG else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]  # Logs to stderr by default
)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP("social-analytics")

# Initialize Bang API client
bang_client = BangAPIClient()


# ==========================================
# MCP Tools - Instagram
# ==========================================

@mcp.tool()
async def get_instagram_insights(
    metric: str,
    profile_id: Optional[str] = None,
    date_range: Optional[str] = None,
    group_by: Optional[str] = None,
    aggregation: Optional[str] = None
) -> str:
    """Get Instagram insights and metrics from Bang API.

    Retrieves Instagram analytics data with optional filtering, grouping, and aggregation.
    Useful for understanding account performance, engagement rates, and content reach.

    Args:
        metric: Metric to retrieve (e.g., 'reach', 'impressions', 'engagement', 'followers', 'profile_views')
        profile_id: Optional profile ID to filter results for a specific account
        date_range: Optional date range filter (e.g., 'last_7_days', 'last_30_days', 'last_90_days')
        group_by: Optional grouping for time series data (e.g., 'day', 'week', 'month')
        aggregation: Optional aggregation method (e.g., 'sum', 'avg', 'max', 'min')
    """
    try:
        logger.info(f"Tool call: get_instagram_insights - metric={metric}")

        result = await bang_client.get_instagram_insights(
            metric=metric,
            profile_id=profile_id,
            date_range=date_range,
            group_by=group_by,
            aggregation=aggregation
        )

        return json.dumps({"success": True, "data": result}, indent=2)

    except Exception as e:
        logger.error(f"Error in get_instagram_insights: {e}")
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def get_instagram_feed(
    profile_id: Optional[str] = None,
    date_range: Optional[str] = None,
    limit: int = 50
) -> str:
    """Get Instagram feed posts from Bang API.

    Retrieves recent Instagram posts with their metadata, engagement metrics,
    and content information. Useful for analyzing content performance.

    Args:
        profile_id: Optional profile ID to filter posts for a specific account
        date_range: Optional date range filter (e.g., 'last_7_days', 'last_30_days')
        limit: Maximum number of posts to return (1-100, default: 50)
    """
    try:
        logger.info(f"Tool call: get_instagram_feed - limit={limit}")

        # Clamp limit to valid range
        limit = max(1, min(100, limit))

        result = await bang_client.get_instagram_feed(
            profile_id=profile_id,
            date_range=date_range,
            limit=limit
        )

        return json.dumps({"success": True, "data": result}, indent=2)

    except Exception as e:
        logger.error(f"Error in get_instagram_feed: {e}")
        return json.dumps({"success": False, "error": str(e)})


# ==========================================
# MCP Tools - Facebook
# ==========================================

@mcp.tool()
async def get_facebook_insights(
    metric: str,
    profile_id: Optional[str] = None,
    date_range: Optional[str] = None,
    group_by: Optional[str] = None,
    aggregation: Optional[str] = None
) -> str:
    """Get Facebook insights and metrics from Bang API.

    Retrieves Facebook Page analytics data with optional filtering, grouping, and aggregation.
    Useful for understanding page performance, reach, and engagement.

    Args:
        metric: Metric to retrieve (e.g., 'page_impressions', 'page_engaged_users', 'page_fans', 'page_views')
        profile_id: Optional profile ID to filter results for a specific page
        date_range: Optional date range filter (e.g., 'last_7_days', 'last_30_days', 'last_90_days')
        group_by: Optional grouping for time series data (e.g., 'day', 'week', 'month')
        aggregation: Optional aggregation method (e.g., 'sum', 'avg', 'max', 'min')
    """
    try:
        logger.info(f"Tool call: get_facebook_insights - metric={metric}")

        result = await bang_client.get_facebook_insights(
            metric=metric,
            profile_id=profile_id,
            date_range=date_range,
            group_by=group_by,
            aggregation=aggregation
        )

        return json.dumps({"success": True, "data": result}, indent=2)

    except Exception as e:
        logger.error(f"Error in get_facebook_insights: {e}")
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def get_facebook_feed(
    profile_id: Optional[str] = None,
    date_range: Optional[str] = None,
    limit: int = 50
) -> str:
    """Get Facebook feed posts from Bang API.

    Retrieves recent Facebook posts with their metadata, engagement metrics,
    and content information. Useful for analyzing content performance.

    Args:
        profile_id: Optional profile ID to filter posts for a specific page
        date_range: Optional date range filter (e.g., 'last_7_days', 'last_30_days')
        limit: Maximum number of posts to return (1-100, default: 50)
    """
    try:
        logger.info(f"Tool call: get_facebook_feed - limit={limit}")

        # Clamp limit to valid range
        limit = max(1, min(100, limit))

        result = await bang_client.get_facebook_feed(
            profile_id=profile_id,
            date_range=date_range,
            limit=limit
        )

        return json.dumps({"success": True, "data": result}, indent=2)

    except Exception as e:
        logger.error(f"Error in get_facebook_feed: {e}")
        return json.dumps({"success": False, "error": str(e)})


# ==========================================
# MCP Tools - Profiles
# ==========================================

@mcp.tool()
async def list_profiles() -> str:
    """List all cached social media profiles.

    Retrieves all available social media profiles (Instagram and Facebook)
    from the Bang API cache. Useful for discovering which accounts are
    available for analysis.
    """
    try:
        logger.info("Tool call: list_profiles")

        result = await bang_client.list_profiles()

        return json.dumps({"success": True, "data": result}, indent=2)

    except Exception as e:
        logger.error(f"Error in list_profiles: {e}")
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def get_profile(
    profile_id: str,
    include_insights: bool = False
) -> str:
    """Get detailed information about a specific social media profile.

    Retrieves detailed profile information including metadata and optionally
    recent insights data. Useful for understanding a specific account's
    current state and recent performance.

    Args:
        profile_id: The unique identifier for the profile to retrieve
        include_insights: Whether to include recent insights data in the response (default: False)
    """
    try:
        logger.info(f"Tool call: get_profile - profile_id={profile_id}")

        result = await bang_client.get_profile(
            profile_id=profile_id,
            include_insights=include_insights
        )

        return json.dumps({"success": True, "data": result}, indent=2)

    except Exception as e:
        logger.error(f"Error in get_profile: {e}")
        return json.dumps({"success": False, "error": str(e)})


# ==========================================
# Main Entry Point
# ==========================================

def main():
    """Run the MCP server in STDIO mode."""
    logger.info("Starting Social Analytics MCP Server (STDIO mode)...")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
