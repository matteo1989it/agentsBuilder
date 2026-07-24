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
from fastapi import HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Depends

from app.config import settings
import hashlib
import base64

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


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security), request: Request = None) -> Dict[str, Any]:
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

        # Decode header to get key ID and algorithm
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        alg = unverified_header.get("alg")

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

        # Validate algorithm and verify token using the alg declared in the header
        supported_algs = {
            "RS256",
            "RS384",
            "RS512",
            "PS256",
            "PS384",
            "PS512",
            "ES256",
            "ES384",
            "ES512",
        }

        if not alg or alg not in supported_algs:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: unsupported alg '{alg}'"
            )

        # Inspect unverified claims to report audience for debugging
        try:
            unverified_claims = jwt.get_unverified_claims(token)
            aud_in_token = unverified_claims.get('aud')
        except Exception:
            aud_in_token = None

        expected_aud = settings.LOGTO_AUDIENCE or settings.LOGTO_APP_ID
        logger.debug(f"Token alg={alg} kid={kid} aud_in_token={aud_in_token} expected_aud={expected_aud}")

        # If an expected audience is configured, pass it to the decoder so it is validated.
        decode_options = {
            "verify_signature": True,
            "verify_exp": True,
            "verify_iat": True,
            # Let our code perform at_hash verification manually so we can use an optional access token
            "verify_at_hash": False,
        }

        try:
            if expected_aud:
                payload = jwt.decode(token, key, algorithms=[alg], audience=expected_aud, options=decode_options)
            else:
                # No audience enforced by configuration; decode without audience param
                payload = jwt.decode(token, key, algorithms=[alg], options=decode_options)
        except JWTError as e:
            logger.warning(f"JWT verification failed (alg={alg}, kid={kid}, aud_in_token={aud_in_token}): {e}")
            raise

        # Manual at_hash verification: check 'at_hash' claim against provided access token (if any)
        at_hash_claim = payload.get("at_hash")
        if at_hash_claim:
            # Read optional access token from header (X-Access-Token)
            access_token_header = None
            if request is not None:
                access_token_header = request.headers.get("x-access-token")

            if not access_token_header:
                logger.warning("JWT verification: No access_token provided to compare against at_hash claim. Skipping at_hash strict validation.")
            else:
                # Compute expected at_hash value based on token alg
                def _compute_at_hash(access_token_value: str, alg_value: str) -> str:
                    if not access_token_value:
                        return ""
                    if "256" in alg_value:
                        digest = hashlib.sha256(access_token_value.encode("utf-8")).digest()
                    elif "384" in alg_value:
                        digest = hashlib.sha384(access_token_value.encode("utf-8")).digest()
                    elif "512" in alg_value:
                        digest = hashlib.sha512(access_token_value.encode("utf-8")).digest()
                    else:
                        # Default to SHA-256 if unknown
                        digest = hashlib.sha256(access_token_value.encode("utf-8")).digest()

                    half = digest[: len(digest) // 2]
                    b64 = base64.urlsafe_b64encode(half).rstrip(b"=")
                    return b64.decode("utf-8")

                expected_at_hash = _compute_at_hash(access_token_header, alg)
                if expected_at_hash != at_hash_claim:
                    logger.warning("JWT verification failed: at_hash mismatch")
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid token: at_hash does not match provided access token"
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
