"""
Rate Limiting Middleware

Implements token bucket rate limiting with:
- Per-user rate limits (identified by JWT)
- Per-IP rate limits for unauthenticated requests
- Configurable limits per endpoint pattern
- Proper HTTP 429 responses with Retry-After header
"""
import time
import logging
from typing import Dict, Optional, Tuple
from collections import defaultdict
from dataclasses import dataclass, field
from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class RateLimitBucket:
    """Token bucket for rate limiting."""
    tokens: float
    last_update: float
    max_tokens: int
    refill_rate: float  # tokens per second

    def consume(self, tokens: int = 1) -> Tuple[bool, float]:
        """
        Try to consume tokens from bucket.

        Returns:
            Tuple of (success, wait_time_seconds)
        """
        now = time.time()
        elapsed = now - self.last_update

        # Refill tokens based on time elapsed
        self.tokens = min(
            self.max_tokens,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_update = now

        if self.tokens >= tokens:
            self.tokens -= tokens
            return True, 0
        else:
            # Calculate wait time until enough tokens are available
            deficit = tokens - self.tokens
            wait_time = deficit / self.refill_rate
            return False, wait_time


class RateLimitStore:
    """
    In-memory rate limit storage.

    For production with multiple instances, replace with Redis.
    """

    def __init__(self):
        self._buckets: Dict[str, RateLimitBucket] = {}
        self._cleanup_interval = 300  # 5 minutes
        self._last_cleanup = time.time()

    def get_bucket(
        self,
        key: str,
        max_tokens: int,
        refill_rate: float
    ) -> RateLimitBucket:
        """Get or create a rate limit bucket for a key."""
        # Periodic cleanup of old buckets
        self._maybe_cleanup()

        if key not in self._buckets:
            self._buckets[key] = RateLimitBucket(
                tokens=max_tokens,
                last_update=time.time(),
                max_tokens=max_tokens,
                refill_rate=refill_rate
            )

        return self._buckets[key]

    def _maybe_cleanup(self):
        """Remove stale buckets to prevent memory leaks."""
        now = time.time()
        if now - self._last_cleanup > self._cleanup_interval:
            # Remove buckets not accessed in last 10 minutes
            stale_keys = [
                key for key, bucket in self._buckets.items()
                if now - bucket.last_update > 600
            ]
            for key in stale_keys:
                del self._buckets[key]

            if stale_keys:
                logger.debug(f"Cleaned up {len(stale_keys)} stale rate limit buckets")

            self._last_cleanup = now


# Global rate limit store
rate_limit_store = RateLimitStore()


# Endpoint-specific rate limits (requests per minute)
ENDPOINT_LIMITS = {
    # Chat endpoints - lower limits due to LLM cost
    "/api/chat": 20,
    "/ws/chat": 10,

    # Auth endpoints - prevent brute force
    "/api/users/sync": 30,

    # Workflow execution - resource intensive
    "/api/workflows/{id}/execute": 30,

    # Search - potentially expensive
    "/api/search": 60,

    # Document upload - resource intensive
    "/api/documents": 30,

    # Default for all other endpoints
    "default": settings.RATE_LIMIT_PER_MINUTE,
}


def get_rate_limit_for_path(path: str) -> int:
    """Get rate limit for a specific path."""
    # Check exact matches first
    if path in ENDPOINT_LIMITS:
        return ENDPOINT_LIMITS[path]

    # Check prefix matches
    for pattern, limit in ENDPOINT_LIMITS.items():
        if pattern != "default" and path.startswith(pattern.replace("{id}", "")):
            return limit

    return ENDPOINT_LIMITS["default"]


def get_client_identifier(request: Request) -> str:
    """
    Get a unique identifier for the client.

    Uses user_id from JWT if authenticated, otherwise falls back to IP.
    """
    # Check for authenticated user
    if hasattr(request.state, "user") and request.state.user:
        user_id = request.state.user.get("_id") or request.state.user.get("sub")
        if user_id:
            return f"user:{user_id}"

    # Fall back to IP address
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Take the first IP in the chain (original client)
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"

    return f"ip:{ip}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware for FastAPI.

    Implements token bucket algorithm with per-user and per-IP limits.
    """

    # Paths to skip rate limiting
    SKIP_PATHS = {
        "/health",
        "/health/detailed",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/",
    }

    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting."""
        path = request.url.path

        # Skip rate limiting for health checks and docs
        if path in self.SKIP_PATHS:
            return await call_next(request)

        # Get client identifier and rate limit
        client_id = get_client_identifier(request)
        rate_limit = get_rate_limit_for_path(path)

        # Create bucket key combining client and path prefix
        path_prefix = "/".join(path.split("/")[:3])  # e.g., /api/agents
        bucket_key = f"{client_id}:{path_prefix}"

        # Get or create bucket
        # Convert requests per minute to tokens per second
        refill_rate = rate_limit / 60.0
        bucket = rate_limit_store.get_bucket(
            key=bucket_key,
            max_tokens=rate_limit,
            refill_rate=refill_rate
        )

        # Try to consume a token
        allowed, wait_time = bucket.consume(1)

        if not allowed:
            logger.warning(
                f"Rate limit exceeded for {client_id} on {path}. "
                f"Wait time: {wait_time:.1f}s"
            )

            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded. Please slow down.",
                    "retry_after": round(wait_time, 1)
                },
                headers={
                    "Retry-After": str(int(wait_time) + 1),
                    "X-RateLimit-Limit": str(rate_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time() + wait_time))
                }
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(rate_limit)
        response.headers["X-RateLimit-Remaining"] = str(int(bucket.tokens))
        response.headers["X-RateLimit-Reset"] = str(
            int(time.time() + (rate_limit - bucket.tokens) / refill_rate)
        )

        return response


class WebSocketRateLimiter:
    """
    Rate limiter specifically for WebSocket connections.

    Tracks active connections and message rates.
    """

    def __init__(self):
        self._connections: Dict[str, int] = defaultdict(int)
        self._message_buckets: Dict[str, RateLimitBucket] = {}

    def can_connect(self, client_id: str) -> bool:
        """Check if client can open a new WebSocket connection."""
        # Check per-client connection limit (max 5 per client)
        if self._connections[client_id] >= 5:
            logger.warning(f"WebSocket connection limit exceeded for {client_id}")
            return False

        # Check global connection limit
        total_connections = sum(self._connections.values())
        if total_connections >= settings.WEBSOCKET_MAX_CONNECTIONS:
            logger.warning("Global WebSocket connection limit exceeded")
            return False

        return True

    def register_connection(self, client_id: str):
        """Register a new WebSocket connection."""
        self._connections[client_id] += 1
        logger.debug(f"WebSocket connected: {client_id} (total: {sum(self._connections.values())})")

    def unregister_connection(self, client_id: str):
        """Unregister a WebSocket connection."""
        if self._connections[client_id] > 0:
            self._connections[client_id] -= 1
        if self._connections[client_id] == 0:
            del self._connections[client_id]
        logger.debug(f"WebSocket disconnected: {client_id}")

    def can_send_message(self, client_id: str, messages_per_minute: int = 30) -> bool:
        """Check if client can send a WebSocket message."""
        if client_id not in self._message_buckets:
            self._message_buckets[client_id] = RateLimitBucket(
                tokens=messages_per_minute,
                last_update=time.time(),
                max_tokens=messages_per_minute,
                refill_rate=messages_per_minute / 60.0
            )

        allowed, _ = self._message_buckets[client_id].consume(1)
        return allowed


# Global WebSocket rate limiter
websocket_rate_limiter = WebSocketRateLimiter()
