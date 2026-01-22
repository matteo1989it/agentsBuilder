"""
Enhanced RBAC (Role-Based Access Control) models.

Provides fine-grained permissions for organizations, workspaces,
and resources with hierarchical permission inheritance.
"""
from datetime import datetime
from typing import Optional, Dict, List, Set, Any
from pydantic import BaseModel, Field
from bson import ObjectId
from enum import Enum

from .user import PyObjectId


class PermissionType(str, Enum):
    """Types of permissions available in the system."""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    EXECUTE = "execute"
    ADMIN = "admin"
    MANAGE = "manage"
    CREATE = "create"
    UPDATE = "update"
    SHARE = "share"
    APPROVE = "approve"


class ResourceType(str, Enum):
    """Types of resources that can be protected."""
    ORGANIZATION = "organization"
    WORKSPACE = "workspace"
    WORKFLOW = "workflow"
    AGENT = "agent"
    NODE = "node"
    VARIABLE = "variable"
    DOCUMENT = "document"
    CONVERSATION = "conversation"
    MCP_SERVER = "mcp_server"
    USER = "user"
    ROLE = "role"
    PERMISSION = "permission"


class Permission(BaseModel):
    """Individual permission definition."""
    id: str = Field(alias="_id")
    name: str = Field(..., description="Permission name")
    description: str = Field(..., description="Permission description")
    resource_type: ResourceType = Field(..., description="Type of resource this permission applies to")
    action: PermissionType = Field(..., description="Action this permission allows")
    is_system: bool = Field(default=False, description="Whether this is a system permission")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


class Role(BaseModel):
    """Role definition with associated permissions."""
    id: str = Field(alias="_id")
    name: str = Field(..., description="Role name")
    description: str = Field(..., description="Role description")
    organization_id: str = Field(..., description="Organization ID this role belongs to")
    is_system: bool = Field(default=False, description="Whether this is a system role")
    is_default: bool = Field(default=False, description="Whether this is a default role for new users")
    permissions: List[str] = Field(default_factory=list, description="List of permission IDs")
    parent_roles: List[str] = Field(default_factory=list, description="Inherited parent role IDs")
    created_by: str = Field(..., description="User ID who created this role")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


class Workspace(BaseModel):
    """Workspace model for multi-tenant organizations."""
    id: str = Field(alias="_id")
    name: str = Field(..., description="Workspace name")
    description: Optional[str] = Field(None, description="Workspace description")
    organization_id: str = Field(..., description="Organization ID")
    owner_id: str = Field(..., description="User ID who owns this workspace")
    is_active: bool = Field(default=True, description="Whether workspace is active")
    settings: Dict[str, Any] = Field(default_factory=dict, description="Workspace-specific settings")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


class UserWorkspaceMembership(BaseModel):
    """User membership in a workspace with specific role."""
    id: str = Field(alias="_id")
    user_id: str = Field(..., description="User ID")
    workspace_id: str = Field(..., description="Workspace ID")
    role_id: str = Field(..., description="Role ID in this workspace")
    is_active: bool = Field(default=True, description="Whether membership is active")
    invited_by: str = Field(..., description="User ID who sent the invitation")
    invited_at: datetime = Field(default_factory=datetime.utcnow)
    joined_at: Optional[datetime] = None
    left_at: Optional[datetime] = None
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


class ResourcePermission(BaseModel):
    """Specific permission assignment for a resource."""
    id: str = Field(alias="_id")
    resource_type: ResourceType = Field(..., description="Type of resource")
    resource_id: str = Field(..., description="Resource ID")
    user_id: Optional[str] = Field(None, description="User ID this permission applies to")
    workspace_id: Optional[str] = Field(None, description="Workspace ID this permission applies to")
    role_id: Optional[str] = Field(None, description="Role ID this permission applies to")
    permission_id: str = Field(..., description="Permission ID")
    granted_by: str = Field(..., description="User ID who granted this permission")
    granted_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    conditions: Dict[str, Any] = Field(default_factory=dict, description="Additional conditions for this permission")
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


# Request/Response models
class PermissionCreate(BaseModel):
    """Request model for creating a permission."""
    name: str = Field(..., description="Permission name")
    description: str = Field(..., description="Permission description")
    resource_type: ResourceType = Field(..., description="Type of resource")
    action: PermissionType = Field(..., description="Action this permission allows")
    is_system: bool = Field(default=False, description="Whether this is a system permission")


class PermissionUpdate(BaseModel):
    """Request model for updating a permission."""
    name: Optional[str] = Field(None, description="Permission name")
    description: Optional[str] = Field(None, description="Permission description")
    action: Optional[PermissionType] = Field(None, description="Action this permission allows")


class RoleCreate(BaseModel):
    """Request model for creating a role."""
    name: str = Field(..., description="Role name")
    description: str = Field(..., description="Role description")
    organization_id: str = Field(..., description="Organization ID")
    permissions: List[str] = Field(default_factory=list, description="List of permission IDs")
    parent_roles: List[str] = Field(default_factory=list, description="Inherited parent role IDs")
    is_default: bool = Field(default=False, description="Whether this is a default role")


class RoleUpdate(BaseModel):
    """Request model for updating a role."""
    name: Optional[str] = Field(None, description="Role name")
    description: Optional[str] = Field(None, description="Role description")
    permissions: Optional[List[str]] = Field(None, description="List of permission IDs")
    parent_roles: Optional[List[str]] = Field(None, description="Inherited parent role IDs")
    is_default: Optional[bool] = Field(None, description="Whether this is a default role")


class WorkspaceCreate(BaseModel):
    """Request model for creating a workspace."""
    name: str = Field(..., description="Workspace name")
    description: Optional[str] = Field(None, description="Workspace description")
    organization_id: str = Field(..., description="Organization ID")
    settings: Dict[str, Any] = Field(default_factory=dict, description="Workspace-specific settings")


class WorkspaceUpdate(BaseModel):
    """Request model for updating a workspace."""
    name: Optional[str] = Field(None, description="Workspace name")
    description: Optional[str] = Field(None, description="Workspace description")
    is_active: Optional[bool] = Field(None, description="Whether workspace is active")
    settings: Optional[Dict[str, Any]] = Field(None, description="Workspace-specific settings")


class UserMembershipCreate(BaseModel):
    """Request model for creating user workspace membership."""
    user_id: str = Field(..., description="User ID")
    workspace_id: str = Field(..., description="Workspace ID")
    role_id: str = Field(..., description="Role ID in this workspace")


class ResourcePermissionCreate(BaseModel):
    """Request model for creating a resource permission."""
    resource_type: ResourceType = Field(..., description="Type of resource")
    resource_id: str = Field(..., description="Resource ID")
    user_id: Optional[str] = Field(None, description="User ID this permission applies to")
    workspace_id: Optional[str] = Field(None, description="Workspace ID this permission applies to")
    role_id: Optional[str] = Field(None, description="Role ID this permission applies to")
    permission_id: str = Field(..., description="Permission ID")
    expires_at: Optional[datetime] = Field(None, description="When this permission expires")
    conditions: Dict[str, Any] = Field(default_factory=dict, description="Additional conditions")


class PermissionCheck(BaseModel):
    """Request model for checking permissions."""
    resource_type: ResourceType = Field(..., description="Type of resource")
    resource_id: str = Field(..., description="Resource ID")
    action: PermissionType = Field(..., description="Action to check")
    user_id: Optional[str] = Field(None, description="User ID (alternative to context)")
    workspace_id: Optional[str] = Field(None, description="Workspace ID (alternative to context)")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context for permission check")


class PermissionCheckResult(BaseModel):
    """Result of permission check."""
    allowed: bool = Field(..., description="Whether the action is allowed")
    reason: Optional[str] = Field(None, description="Reason for denial")
    permissions_used: List[str] = Field(default_factory=list, description="Permissions that granted access")
    conditions_met: Dict[str, bool] = Field(default_factory=dict, description="Whether conditions were met")