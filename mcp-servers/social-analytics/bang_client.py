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

    async def get_instagram_insights(
        self,
        metric: str,
        profile_id: Optional[str] = None,
        date_range: Optional[str] = None,
        group_by: Optional[str] = None,
        aggregation: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get Instagram insights from Bang API.

        Args:
            metric: Metric to retrieve (e.g., 'reach', 'impressions', 'engagement')
            profile_id: Optional profile ID filter
            date_range: Optional date range filter (e.g., 'last_7_days', 'last_30_days')
            group_by: Optional grouping (e.g., 'day', 'week', 'month')
            aggregation: Optional aggregation method (e.g., 'sum', 'avg', 'max', 'min')

        Returns:
            Dictionary containing Instagram insights

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/instagram/insights/{metric}"

                params = {}
                if profile_id:
                    params["profile_id"] = profile_id
                if date_range:
                    params["date_range"] = date_range
                if group_by:
                    params["group_by"] = group_by
                if aggregation:
                    params["aggregation"] = aggregation

                logger.info(f"Fetching Instagram insights for metric: {metric}")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved Instagram insights for {metric}")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching Instagram insights: {e}")
            raise

    async def get_facebook_insights(
        self,
        metric: str,
        profile_id: Optional[str] = None,
        date_range: Optional[str] = None,
        group_by: Optional[str] = None,
        aggregation: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get Facebook insights from Bang API.

        Args:
            metric: Metric to retrieve (e.g., 'page_impressions', 'page_engaged_users')
            profile_id: Optional profile ID filter
            date_range: Optional date range filter (e.g., 'last_7_days', 'last_30_days')
            group_by: Optional grouping (e.g., 'day', 'week', 'month')
            aggregation: Optional aggregation method (e.g., 'sum', 'avg', 'max', 'min')

        Returns:
            Dictionary containing Facebook insights

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/facebook/insights/{metric}"

                params = {}
                if profile_id:
                    params["profile_id"] = profile_id
                if date_range:
                    params["date_range"] = date_range
                if group_by:
                    params["group_by"] = group_by
                if aggregation:
                    params["aggregation"] = aggregation

                logger.info(f"Fetching Facebook insights for metric: {metric}")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved Facebook insights for {metric}")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching Facebook insights: {e}")
            raise

    async def list_profiles(self) -> List[Dict[str, Any]]:
        """
        List all cached profiles from Bang API.

        Returns:
            List of profile dictionaries

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/profiles/"

                logger.info("Fetching cached profiles")

                response = await client.get(
                    url,
                    headers=self.headers
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved {len(data)} profiles")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching profiles: {e}")
            raise

    async def get_profile(
        self,
        profile_id: str,
        include_insights: bool = False
    ) -> Dict[str, Any]:
        """
        Get profile details from Bang API.

        Args:
            profile_id: Profile ID to retrieve
            include_insights: Whether to include insights in the response

        Returns:
            Dictionary containing profile details

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/profiles/{profile_id}"

                params = {}
                if include_insights:
                    params["include_insights"] = "true"

                logger.info(f"Fetching profile: {profile_id}")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved profile {profile_id}")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching profile: {e}")
            raise

    async def get_instagram_feed(
        self,
        profile_id: Optional[str] = None,
        date_range: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get Instagram feed posts from Bang API.

        Args:
            profile_id: Optional profile ID filter
            date_range: Optional date range filter
            limit: Maximum number of posts to return

        Returns:
            List of Instagram feed posts

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/instagram/feed"

                params = {"limit": limit}
                if profile_id:
                    params["profile_id"] = profile_id
                if date_range:
                    params["date_range"] = date_range

                logger.info("Fetching Instagram feed")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved {len(data)} Instagram posts")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching Instagram feed: {e}")
            raise

    async def get_facebook_feed(
        self,
        profile_id: Optional[str] = None,
        date_range: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get Facebook feed posts from Bang API.

        Args:
            profile_id: Optional profile ID filter
            date_range: Optional date range filter
            limit: Maximum number of posts to return

        Returns:
            List of Facebook feed posts

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/facebook/feed"

                params = {"limit": limit}
                if profile_id:
                    params["profile_id"] = profile_id
                if date_range:
                    params["date_range"] = date_range

                logger.info("Fetching Facebook feed")

                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Successfully retrieved {len(data)} Facebook posts")

                return data

        except httpx.HTTPError as e:
            logger.error(f"Bang API error fetching Facebook feed: {e}")
            raise

    async def health_check(self) -> bool:
        """
        Check if Bang API is accessible.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                # Use profiles endpoint as health check
                url = f"{self.base_url}/profiles/"

                response = await client.get(
                    url,
                    headers=self.headers
                )
                response.raise_for_status()

                return True

        except Exception as e:
            logger.error(f"Bang API health check failed: {e}")
            return False
