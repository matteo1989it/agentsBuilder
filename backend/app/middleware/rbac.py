"""
RBAC (Role-Based Access Control) middleware.

Provides permission checking and access control for API endpoints.
"""
import logging
from typing import Optional
from fastapi import HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.rbac import get_rbac_service, PermissionCheck, PermissionCheckResult

logger = logging.getLogger(__name__)


class RBACMiddleware:
    """
    RBAC middleware for FastAPI.
    
    Intercepts requests and checks permissions before
    allowing access to protected resources.
    """
    
    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize RBAC middleware."""
        self.db = db
        self.rbac_service = get_rbac_service(db)
    
    async def __call__(self, request: Request, call_next):
        """
        Middleware call handler.
        
        Args:
            request: FastAPI request
            call_next: Next middleware call
            
        Returns:
            Response or next middleware result
        """
        # Get user from request (set by auth middleware)
        user = getattr(request.state, 'user', None)
        
        # Skip permission check for OPTIONS requests
        if request.method == 'OPTIONS':
            return await call_next(request)
        
        # Skip permission check for public endpoints
        if request.url.path.startswith('/api/auth/') or \
           request.url.path.startswith('/health') or \
           request.url.path.startswith('/docs') or \
           request.url.path.startswith('/redoc'):
            return await call_next(request)
        
        # Check permissions for protected endpoints
        if user and request.url.path.startswith('/api/'):
            try:
                # Extract resource information from request
                resource_info = self._extract_resource_info(request)
                
                if resource_info:
                    # Check permission
                    result = await self.rbac_service.check_permission(
                        PermissionCheck(
                            resource_type=resource_info['type'],
                            resource_id=resource_info['id'],
                            action=resource_info['action'],
                            user_id=user['_id'],
                            workspace_id=getattr(user, 'workspace_id', None),
                            context=resource_info.get('context', {})
                        )
                    )
                    
                    if not result.allowed:
                        logger.warning(
                            f"Permission denied: User {user['_id']} "
                            f"attempted {resource_info['action']} on "
                            f"{resource_info['type']}/{resource_info['id']} "
                            f"({result.reason})"
                        )
                        raise HTTPException(
                            status_code=403,
                            detail="Permission denied",
                            headers={
                                "X-Permission-Denied": result.reason,
                                "X-Required-Permission": f"{resource_info['type']}.{resource_info['action']}"
                            }
                        )
                
            except Exception as e:
                logger.error(f"Permission check error: {e}")
                raise HTTPException(status_code=500, detail="Internal server error")
        
        # Continue to next middleware
        return await call_next(request)
    
    def _extract_resource_info(self, request: Request) -> Optional[dict]:
        """
        Extract resource information from request path and method.
        
        Args:
            request: FastAPI request
            
        Returns:
            Resource information dictionary or None
        """
        path_parts = request.url.path.strip('/').split('/')
        
        # /api/{resource_type}/{resource_id}/{action}
        if len(path_parts) >= 3 and path_parts[0] == 'api':
            return {
                'type': path_parts[1],
                'id': path_parts[2],
                'action': self._method_to_action(request.method),
                'context': {
                    'query_params': dict(request.query_params),
                    'headers': dict(request.headers)
                }
            }
        
        return None
    
    def _method_to_action(self, method: str) -> str:
        """
        Convert HTTP method to permission action.
        
        Args:
            method: HTTP method
            
        Returns:
            Permission action string
        """
        mapping = {
            'GET': 'read',
            'POST': 'create',
            'PUT': 'update',
            'PATCH': 'update',
            'DELETE': 'delete'
        }
        return mapping.get(method, 'read')