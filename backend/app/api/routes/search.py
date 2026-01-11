"""
Conversation search API endpoints.

Provides full-text search across conversation history using ElasticSearch.
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from elasticsearch import AsyncElasticsearch
from pydantic import BaseModel

from app.auth.dependencies import require_auth
from app.utils.database import get_elasticsearch
from app.search.service import get_search_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/search", tags=["search"])


class SearchResponse(BaseModel):
    """Search response model."""
    results: list[Dict[str, Any]]
    total: int
    page: int
    page_size: int
    total_pages: int


@router.get("/conversations", response_model=SearchResponse)
async def search_conversations(
    q: str = Query(..., description="Search query", min_length=1),
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    from_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    to_date: Optional[str] = Query(None, description="End date (ISO format)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Results per page"),
    current_user: Dict[str, Any] = Depends(require_auth),
    es: AsyncElasticsearch = Depends(get_elasticsearch)
):
    """
    Search conversation history using full-text search.

    Searches across all user's conversations with optional filters:
    - Agent ID: Search only conversations with specific agent
    - Date range: Filter by message timestamp
    - Pagination: Control result pages

    Args:
        q: Search query string
        agent_id: Optional agent ID filter
        from_date: Optional start date (ISO format)
        to_date: Optional end date (ISO format)
        page: Page number (1-indexed)
        page_size: Results per page (max 100)
        current_user: Authenticated user
        es: ElasticSearch client

    Returns:
        Search results with highlighting and pagination

    Example:
        GET /api/search/conversations?q=engagement+rate&agent_id=123&page=1&page_size=20
    """
    # Parse dates if provided
    from_date_obj = None
    to_date_obj = None

    if from_date:
        try:
            from_date_obj = datetime.fromisoformat(from_date.replace('Z', '+00:00'))
        except ValueError:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid from_date format. Use ISO format (e.g., 2025-01-01T00:00:00Z)"
            )

    if to_date:
        try:
            to_date_obj = datetime.fromisoformat(to_date.replace('Z', '+00:00'))
        except ValueError:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid to_date format. Use ISO format (e.g., 2025-01-31T23:59:59Z)"
            )

    # Get search service
    search_service = get_search_service(es)

    # Perform search (automatically filters by user_id for access control)
    results = await search_service.search(
        query=q,
        user_id=current_user["_id"],
        agent_id=agent_id,
        from_date=from_date_obj,
        to_date=to_date_obj,
        page=page,
        page_size=page_size
    )

    logger.info(f"Search query='{q}' by user={current_user['email']}, found {results['total']} results")

    return results


@router.get("/conversations/suggest")
async def search_suggestions(
    q: str = Query(..., description="Partial query", min_length=2),
    limit: int = Query(5, ge=1, le=20, description="Number of suggestions"),
    current_user: Dict[str, Any] = Depends(require_auth),
    es: AsyncElasticsearch = Depends(get_elasticsearch)
):
    """
    Get search suggestions based on partial query.

    Returns common terms from user's conversation history that match the partial query.

    Args:
        q: Partial search query
        limit: Number of suggestions (max 20)
        current_user: Authenticated user
        es: ElasticSearch client

    Returns:
        List of suggested search terms
    """
    search_service = get_search_service(es)

    # Search with prefix match
    try:
        results = await search_service.search(
            query=q,
            user_id=current_user["_id"],
            page=1,
            page_size=limit
        )

        # Extract unique terms from results
        suggestions = []
        seen_terms = set()

        for result in results["results"]:
            content = result["message_content"]
            # Simple term extraction (could be improved with NLP)
            words = content.lower().split()
            for word in words:
                if word not in seen_terms and q.lower() in word:
                    suggestions.append(word)
                    seen_terms.add(word)
                    if len(suggestions) >= limit:
                        break
            if len(suggestions) >= limit:
                break

        return {"suggestions": suggestions[:limit]}

    except Exception as e:
        logger.error(f"Failed to get suggestions: {e}")
        return {"suggestions": []}
