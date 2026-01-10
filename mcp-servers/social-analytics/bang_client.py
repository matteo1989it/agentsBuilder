"""
Bang API Client

Client for calling the Bang API to retrieve Meta (Instagram/Facebook) metrics.
"""
import logging
from typing import Dict, Any, Optional, List
import httpx

from config import settings

logger = logging.getLogger(__name__)


class BangAPIClient:
    """Client for Bang API integration."""

    def __init__(self):
        """Initialize Bang API client."""
        self.base_url = settings.BANG_API_URL.rstrip('/')
        self.headers = settings.bang_headers
        self.timeout = settings.BANG_API_TIMEOUT

    async def get_instagram_metrics(
        self,
        profile_id: str,
        metrics: Optional[List[str]] = None,
        period: str = "last_30_days"
    ) -> Dict[str, Any]:
        """
        Get Instagram metrics for a profile.

        Args:
            profile_id: Instagram profile ID
            metrics: List of metric names to retrieve (None = all available)
            period: Time period for metrics

        Returns:
            Dictionary containing Instagram metrics

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Construct endpoint - adjust based on actual Bang API structure
                url = f"{self.base_url}/instagram/{profile_id}/metrics"

                params = {"period": period}
                if metrics:
                    params["metrics"] = ",".join(metrics)

                logger.info(f"Fetching Instagram metrics for profile: {profile_id}")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved Instagram metrics for {profile_id}")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching Instagram metrics: {e}")
            raise

    async def get_facebook_metrics(
        self,
        page_id: str,
        metrics: Optional[List[str]] = None,
        period: str = "last_30_days"
    ) -> Dict[str, Any]:
        """
        Get Facebook metrics for a page.

        Args:
            page_id: Facebook page ID
            metrics: List of metric names to retrieve
            period: Time period for metrics

        Returns:
            Dictionary containing Facebook metrics

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/facebook/{page_id}/metrics"

                params = {"period": period}
                if metrics:
                    params["metrics"] = ",".join(metrics)

                logger.info(f"Fetching Facebook metrics for page: {page_id}")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved Facebook metrics for {page_id}")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching Facebook metrics: {e}")
            raise

    async def get_meta_insights(
        self,
        profile_id: str,
        platform: str = "instagram",
        period: str = "last_30_days"
    ) -> Dict[str, Any]:
        """
        Get comprehensive Meta insights for a profile.

        Args:
            profile_id: Profile/Page ID
            platform: Platform type ("instagram" or "facebook")
            period: Time period for insights

        Returns:
            Dictionary containing comprehensive insights

        Raises:
            httpx.HTTPError: If API request fails
        """
        if platform.lower() == "instagram":
            return await self.get_instagram_metrics(profile_id, period=period)
        elif platform.lower() == "facebook":
            return await self.get_facebook_metrics(profile_id, period=period)
        else:
            raise ValueError(f"Unsupported platform: {platform}")

    async def get_available_metrics(self, platform: str = "instagram") -> List[str]:
        """
        Get list of available metrics for a platform.

        Args:
            platform: Platform type ("instagram" or "facebook")

        Returns:
            List of available metric names

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/{platform}/metrics/available"

                logger.info(f"Fetching available metrics for {platform}")

                response = await client.get(
                    url,
                    headers=self.headers
                )
                response.raise_for_status()

                data = response.json()

                # Assuming API returns {"metrics": ["metric1", "metric2", ...]}
                return data.get("metrics", [])

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching available metrics: {e}")
            # Return common metrics as fallback
            if platform == "instagram":
                return [
                    "followers_count",
                    "engagement_rate",
                    "impressions",
                    "reach",
                    "profile_views",
                    "website_clicks"
                ]
            else:
                return [
                    "page_fans",
                    "page_engagement",
                    "page_impressions",
                    "page_reach",
                    "post_engagement"
                ]

    async def health_check(self) -> bool:
        """
        Check if Bang API is accessible.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                # Try a simple endpoint - adjust based on actual API
                url = f"{self.base_url}/health"

                response = await client.get(
                    url,
                    headers=self.headers
                )
                response.raise_for_status()

                return True

        except Exception as e:
            logger.error(f"Bang API health check failed: {e}")
            return False
