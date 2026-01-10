"""
LogTo JWT verification using JWKS.

Verifies JWT tokens issued by LogTo by:
1. Fetching JWKS from LogTo endpoint
2. Verifying token signature
3. Checking expiration
4. Extracting user claims
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import httpx
from jose import jwt, JWTError
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Depends

from app.config import settings

logger = logging.getLogger(__name__)
security = HTTPBearer()

# Cache for JWKS to avoid fetching on every request
_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_cache_time: Optional[datetime] = None
_jwks_cache_ttl = timedelta(hours=1)


async def get_jwks() -> Dict[str, Any]:
    """
    Fetch JWKS from LogTo endpoint with caching.

    Returns:
        JWKS dictionary containing public keys
    """
    global _jwks_cache, _jwks_cache_time

    # Check cache
    if _jwks_cache and _jwks_cache_time:
        if datetime.utcnow() - _jwks_cache_time < _jwks_cache_ttl:
            return _jwks_cache

    # Fetch JWKS
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(settings.jwks_url, timeout=10.0)
            response.raise_for_status()
            jwks = response.json()

            # Update cache
            _jwks_cache = jwks
            _jwks_cache_time = datetime.utcnow()

            logger.info("JWKS fetched and cached successfully")
            return jwks

    except httpx.HTTPError as e:
        logger.error(f"Failed to fetch JWKS from {settings.jwks_url}: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """
    Verify JWT token from LogTo.

    Args:
        credentials: HTTP Bearer token from request header

    Returns:
        Decoded token payload with user claims

    Raises:
        HTTPException: If token is invalid or expired
    """
    token = credentials.credentials

    try:
        # Get JWKS
        jwks = await get_jwks()

        # Decode header to get key ID
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        if not kid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing key ID"
            )

        # Find the matching key in JWKS
        key = None
        for jwk in jwks.get("keys", []):
            if jwk.get("kid") == kid:
                key = jwk
                break

        if not key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: key not found"
            )

        # Verify and decode token
        payload = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
            }
        )

        logger.debug(f"Token verified successfully for user: {payload.get('sub')}")
        return payload

    except JWTError as e:
        logger.warning(f"JWT verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error during token verification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


async def get_current_user(token_payload: Dict[str, Any] = Depends(verify_token)) -> Dict[str, Any]:
    """
    Get current user from verified token.

    Args:
        token_payload: Decoded JWT payload

    Returns:
        User information from token
    """
    user_id = token_payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing subject"
        )

    return {
        "logto_user_id": user_id,
        "email": token_payload.get("email"),
        "name": token_payload.get("name"),
        "picture": token_payload.get("picture"),
    }
