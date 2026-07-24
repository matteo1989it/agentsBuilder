"""
RBAC (Role-Based Access Control) service.

Handles permission checking, role management, and access control
for organizations, workspaces, and resources.
"""
import logging
from typing import Dict, List, Optional, Set, Any, Union
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from .models.rbac import (
    Permission, Role, Workspace, UserWorkspaceMembership,
    ResourcePermission, PermissionType, ResourceType,
    PermissionCheck, PermissionCheckResult
)
from .models.user import User

logger = logging.getLogger(__name__)


class RBACService:
    """
    Service for managing RBAC operations.
    
    Provides methods for:
    - Permission checking and validation
    - Role management and inheritance
    - Workspace membership management
    - Resource permission assignment
    """
    
    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize RBAC service."""
        self.db = db
        self._permission_cache: Dict[str, Permission] = {}
        self._role_cache: Dict[str, Role] = {}
    
    async def initialize_system_permissions(self):
        """Create system-wide permissions."""
        system_permissions = [
            # Organization permissions
            Permission(
                name="organization.read",
                description="Read organization information",
                resource_type=ResourceType.ORGANIZATION,
                action=PermissionType.READ,
                is_system=True
            ),
            Permission(
                name="organization.write",
                description="Modify organization settings",
                resource_type=ResourceType.ORGANIZATION,
                action=PermissionType.WRITE,
                is_system=True
            ),
            Permission(
                name="organization.admin",
                description="Full administrative access to organization",
                resource_type=ResourceType.ORGANIZATION,
                action=PermissionType.ADMIN,
                is_system=True
            ),
            
            # Workspace permissions
            Permission(
                name="workspace.read",
                description="Read workspace information",
                resource_type=ResourceType.WORKSPACE,
                action=PermissionType.READ,
                is_system=True
            ),
            Permission(
                name="workspace.write",
                description="Modify workspace settings",
                resource_type=ResourceType.WORKSPACE,
                action=PermissionType.WRITE,
                is_system=True
            ),
            Permission(
                name="workspace.manage",
                description="Manage workspace members and settings",
                resource_type=ResourceType.WORKSPACE,
                action=PermissionType.MANAGE,
                is_system=True
            ),
            
            # Workflow permissions
            Permission(
                name="workflow.read",
                description="Read workflow definitions",
                resource_type=ResourceType.WORKFLOW,
                action=PermissionType.READ,
                is_system=True
            ),
            Permission(
                name="workflow.create",
                description="Create new workflows",
                resource_type=ResourceType.WORKFLOW,
                action=PermissionType.CREATE,
                is_system=True
            ),
            Permission(
                name="workflow.update",
                description="Update existing workflows",
                resource_type=ResourceType.WORKFLOW,
                action=PermissionType.UPDATE,
                is_system=True
            ),
            Permission(
                name="workflow.delete",
                description="Delete workflows",
                resource_type=ResourceType.WORKFLOW,
                action=PermissionType.DELETE,
                is_system=True
            ),
            Permission(
                name="workflow.execute",
                description="Execute workflows",
                resource_type=ResourceType.WORKFLOW,
                action=PermissionType.EXECUTE,
                is_system=True
            ),
            
            # Agent permissions
            Permission(
                name="agent.read",
                description="Read agent configurations",
                resource_type=ResourceType.AGENT,
                action=PermissionType.READ,
                is_system=True
            ),
            Permission(
                name="agent.create",
                description="Create new agents",
                resource_type=ResourceType.AGENT,
                action=PermissionType.CREATE,
                is_system=True
            ),
            Permission(
                name="agent.update",
                description="Update existing agents",
                resource_type=ResourceType.AGENT,
                action=PermissionType.UPDATE,
                is_system=True
            ),
            Permission(
                name="agent.delete",
                description="Delete agents",
                resource_type=ResourceType.AGENT,
                action=PermissionType.DELETE,
                is_system=True
            ),
            Permission(
                name="agent.execute",
                description="Execute agents",
                resource_type=ResourceType.AGENT,
                action=PermissionType.EXECUTE,
                is_system=True
            ),
            
            # Node permissions
            Permission(
                name="node.read",
                description="Read node configurations",
                resource_type=ResourceType.NODE,
                action=PermissionType.READ,
                is_system=True
            ),
            Permission(
                name="node.create",
                description="Create new nodes",
                resource_type=ResourceType.NODE,
                action=PermissionType.CREATE,
                is_system=True
            ),
            Permission(
                name="node.update",
                description="Update existing nodes",
                resource_type=ResourceType.NODE,
                action=PermissionType.UPDATE,
                is_system=True
            ),
            Permission(
                name="node.delete",
                description="Delete nodes",
                resource_type=ResourceType.NODE,
                action=PermissionType.DELETE,
                is_system=True
            ),
            
            # User management permissions
            Permission(
                name="user.read",
                description="Read user information",
                resource_type=ResourceType.USER,
                action=PermissionType.READ,
                is_system=True
            ),
            Permission(
                name="user.create",
                description="Create new users",
                resource_type=ResourceType.USER,
                action=PermissionType.CREATE,
                is_system=True
            ),
            Permission(
                name="user.update",
                description="Update existing users",
                resource_type=ResourceType.USER,
                action=PermissionType.UPDATE,
                is_system=True
            ),
            Permission(
                name="user.delete",
                description="Delete users",
                resource_type=ResourceType.USER,
                action=PermissionType.DELETE,
                is_system=True
            ),
            Permission(
                name="user.manage",
                description="Manage user roles and permissions",
                resource_type=ResourceType.USER,
                action=PermissionType.MANAGE,
                is_system=True
            ),
        ]
        
        for permission in system_permissions:
            await self.db.permissions.insert_one(permission.dict(by_alias=True))
            self._permission_cache[permission.name] = permission
        
        logger.info(f"Created {len(system_permissions)} system permissions")
    
    async def initialize_system_roles(self):
        """Create system-wide roles."""
        # Get system permissions
        permissions = await self.db.permissions.find({"is_system": True}).to_list(None)
        permission_map = {p["name"]: p["_id"] for p in permissions}
        
        system_roles = [
            Role(
                name="organization_owner",
                description="Full owner of the organization",
                organization_id="system",
                is_system=True,
                is_default=False,
                permissions=[
                    permission_map["organization.read"],
                    permission_map["organization.write"],
                    permission_map["organization.admin"],
                    permission_map["workspace.read"],
                    permission_map["workspace.write"],
                    permission_map["workspace.manage"],
                    permission_map["user.read"],
                    permission_map["user.create"],
                    permission_map["user.update"],
                    permission_map["user.delete"],
                    permission_map["user.manage"],
                ],
                parent_roles=[],
                created_by="system"
            ),
            Role(
                name="workspace_admin",
                description="Administrator of a workspace",
                organization_id="system",
                is_system=True,
                is_default=False,
                permissions=[
                    permission_map["workspace.read"],
                    permission_map["workspace.write"],
                    permission_map["workspace.manage"],
                    permission_map["workflow.read"],
                    permission_map["workflow.create"],
                    permission_map["workflow.update"],
                    permission_map["workflow.delete"],
                    permission_map["workflow.execute"],
                    permission_map["agent.read"],
                    permission_map["agent.create"],
                    permission_map["agent.update"],
                    permission_map["agent.delete"],
                    permission_map["agent.execute"],
                    permission_map["node.read"],
                    permission_map["node.create"],
                    permission_map["node.update"],
                    permission_map["node.delete"],
                ],
                parent_roles=[],
                created_by="system"
            ),
            Role(
                name="workspace_member",
                description="Regular member of a workspace",
                organization_id="system",
                is_system=True,
                is_default=True,
                permissions=[
                    permission_map["workspace.read"],
                    permission_map["workflow.read"],
                    permission_map["workflow.execute"],
                    permission_map["agent.read"],
                    permission_map["agent.execute"],
                    permission_map["node.read"],
                ],
                parent_roles=[],
                created_by="system"
            ),
            Role(
                name="workflow_developer",
                description="Developer who can create and modify workflows",
                organization_id="system",
                is_system=True,
                is_default=False,
                permissions=[
                    permission_map["workspace.read"],
                    permission_map["workflow.read"],
                    permission_map["workflow.create"],
                    permission_map["workflow.update"],
                    permission_map["workflow.execute"],
                    permission_map["agent.read"],
                    permission_map["agent.execute"],
                    permission_map["node.read"],
                    permission_map["node.create"],
                    permission_map["node.update"],
                ],
                parent_roles=[],
                created_by="system"
            ),
        ]
        
        for role in system_roles:
            await self.db.roles.insert_one(role.dict(by_alias=True))
            self._role_cache[role.name] = role
        
        logger.info(f"Created {len(system_roles)} system roles")
    
    async def check_permission(self, check: PermissionCheck) -> PermissionCheckResult:
        """
        Check if a user has permission to perform an action.
        
        Args:
            check: Permission check request
            
        Returns:
            Permission check result
        """
        # Build permission context
        context = check.context or {}
        
        # Get all applicable permissions for the user
        user_permissions = await self._get_user_permissions(
            user_id=check.user_id,
            workspace_id=check.workspace_id,
            resource_type=check.resource_type,
            resource_id=check.resource_id
        )
        
        # Check for the specific permission
        target_permission = f"{check.resource_type.value}.{check.action.value}"
        
        # Check direct permission
        if target_permission in user_permissions:
            return PermissionCheckResult(
                allowed=True,
                permissions_used=[target_permission],
                conditions_met={}
            )
        
        # Check for admin permission (grants all actions)
        admin_permission = f"{check.resource_type.value}.admin"
        if admin_permission in user_permissions:
            return PermissionCheckResult(
                allowed=True,
                permissions_used=[admin_permission],
                conditions_met={}
            )
        
        # Check for manage permission (grants read/write/update/create/delete)
        if check.action in [PermissionType.READ, PermissionType.WRITE, PermissionType.UPDATE, 
                           PermissionType.CREATE, PermissionType.DELETE]:
            manage_permission = f"{check.resource_type.value}.manage"
            if manage_permission in user_permissions:
                return PermissionCheckResult(
                    allowed=True,
                    permissions_used=[manage_permission],
                    conditions_met={}
                )
        
        # Permission denied
        return PermissionCheckResult(
            allowed=False,
            reason=f"Permission denied: {target_permission}",
            permissions_used=[],
            conditions_met={}
        )
    
    async def _get_user_permissions(
        self,
        user_id: Optional[str],
        workspace_id: Optional[str],
        resource_type: ResourceType,
        resource_id: str
    ) -> Set[str]:
        """
        Get all permissions for a user based on their roles and direct assignments.
        
        Args:
            user_id: User ID
            workspace_id: Workspace ID
            resource_type: Type of resource
            resource_id: Resource ID
            
        Returns:
            Set of permission names
        """
        permissions = set()
        
        if not user_id:
            return permissions
        
        # Get user's roles in the workspace
        user_roles = await self._get_user_roles(user_id, workspace_id)
        
        # Get permissions from roles (including inherited permissions)
        for role_id in user_roles:
            role_permissions = await self._get_role_permissions(role_id)
            permissions.update(role_permissions)
        
        # Get direct resource permissions
        direct_permissions = await self._get_direct_permissions(
            user_id=user_id,
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        permissions.update(direct_permissions)
        
        return permissions
    
    async def _get_user_roles(self, user_id: str, workspace_id: Optional[str]) -> Set[str]:
        """Get all role IDs for a user in a workspace."""
        roles = set()
        
        if workspace_id:
            # Get workspace-specific roles
            memberships = await self.db.user_workspace_memberships.find({
                "user_id": user_id,
                "workspace_id": workspace_id,
                "is_active": True
            }).to_list(None)
            
            for membership in memberships:
                roles.add(membership["role_id"])
        else:
            # Get organization-level roles
            user = await self.db.users.find_one({"_id": ObjectId(user_id)})
            if user and user.get("role") == "admin":
                # Add organization owner role
                owner_role = await self.db.roles.find_one({
                    "name": "organization_owner",
                    "organization_id": user["org_id"]
                })
                if owner_role:
                    roles.add(str(owner_role["_id"]))
        
        return roles
    
    async def _get_role_permissions(self, role_id: str) -> Set[str]:
        """Get all permissions for a role including inherited permissions."""
        permissions = set()
        visited = set()
        
        async def collect_permissions(role_id: str):
            if role_id in visited:
                return
            visited.add(role_id)
            
            role = await self.db.roles.find_one({"_id": ObjectId(role_id)})
            if not role:
                return
            
            # Add direct permissions
            for permission_id in role.get("permissions", []):
                permission = await self._get_permission_by_id(permission_id)
                if permission:
                    permissions.add(permission["name"])
            
            # Recursively collect parent role permissions
            for parent_role_id in role.get("parent_roles", []):
                await collect_permissions(parent_role_id)
        
        await collect_permissions(role_id)
        return permissions
    
    async def _get_direct_permissions(
        self,
        user_id: str,
        workspace_id: Optional[str],
        resource_type: ResourceType,
        resource_id: str
    ) -> Set[str]:
        """Get directly assigned permissions for a user on a resource."""
        permissions = set()
        
        # Query direct permissions
        query = {
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "expires_at": {"$gt": datetime.utcnow()}
        }
        
        if workspace_id:
            query["workspace_id"] = workspace_id
        
        direct_perms = await self.db.resource_permissions.find(query).to_list(None)
        
        for perm in direct_perms:
            permission = await self._get_permission_by_id(perm["permission_id"])
            if permission:
                permissions.add(permission["name"])
        
        return permissions
    
    async def _get_permission_by_id(self, permission_id: str) -> Optional[Permission]:
        """Get permission by ID with caching."""
        if permission_id in self._permission_cache:
            return self._permission_cache[permission_id]
        
        permission = await self.db.permissions.find_one({"_id": ObjectId(permission_id)})
        if permission:
            permission_obj = Permission(**permission)
            self._permission_cache[permission_id] = permission_obj
            return permission_obj
        
        return None
    
    async def create_workspace(self, workspace: WorkspaceCreate, owner_id: str) -> Workspace:
        """Create a new workspace and assign owner role."""
        # Create workspace
        workspace_doc = workspace.dict()
        workspace_doc["owner_id"] = owner_id
        workspace_doc["created_at"] = datetime.utcnow()
        
        result = await self.db.workspaces.insert_one(workspace_doc)
        workspace_id = str(result.inserted_id)
        
        # Get workspace admin role
        admin_role = await self.db.roles.find_one({
            "name": "workspace_admin",
            "organization_id": workspace_doc["organization_id"]
        })
        
        if admin_role:
            # Create owner membership
            membership = UserWorkspaceMembership(
                user_id=owner_id,
                workspace_id=workspace_id,
                role_id=str(admin_role["_id"]),
                invited_by=owner_id,
                is_active=True
            )
            
            await self.db.user_workspace_memberships.insert_one(
                membership.dict(by_alias=True)
            )
        
        # Return created workspace
        created_workspace = await self.db.workspaces.find_one({"_id": ObjectId(workspace_id)})
        return Workspace(**created_workspace)
    
    async def add_user_to_workspace(
        self,
        workspace_id: str,
        user_id: str,
        role_id: str,
        invited_by: str
    ) -> UserWorkspaceMembership:
        """Add a user to a workspace with a specific role."""
        membership = UserWorkspaceMembership(
            user_id=user_id,
            workspace_id=workspace_id,
            role_id=role_id,
            invited_by=invited_by,
            is_active=True
        )
        
        result = await self.db.user_workspace_memberships.insert_one(
            membership.dict(by_alias=True)
        )
        
        # Return created membership
        created_membership = await self.db.user_workspace_memberships.find_one({
            "_id": result.inserted_id
        })
        return UserWorkspaceMembership(**created_membership)
    
    async def remove_user_from_workspace(self, workspace_id: str, user_id: str) -> bool:
        """Remove a user from a workspace."""
        result = await self.db.user_workspace_memberships.delete_one({
            "user_id": user_id,
            "workspace_id": workspace_id
        })
        
        return result.deleted_count > 0
    
    async def create_role(self, role: RoleCreate, created_by: str) -> Role:
        """Create a new role."""
        role_doc = role.dict()
        role_doc["created_by"] = created_by
        role_doc["created_at"] = datetime.utcnow()
        
        result = await self.db.roles.insert_one(role_doc)
        role_id = str(result.inserted_id)
        
        # Return created role
        created_role = await self.db.roles.find_one({"_id": ObjectId(role_id)})
        return Role(**created_role)
    
    async def assign_permission(
        self,
        permission: ResourcePermissionCreate,
        granted_by: str
    ) -> ResourcePermission:
        """Assign a permission to a user, role, or workspace."""
        perm_doc = permission.dict()
        perm_doc["granted_by"] = granted_by
        perm_doc["granted_at"] = datetime.utcnow()
        
        result = await self.db.resource_permissions.insert_one(perm_doc)
        perm_id = str(result.inserted_id)
        
        # Return created permission
        created_perm = await self.db.resource_permissions.find_one({
            "_id": ObjectId(perm_id)
        })
        return ResourcePermission(**created_perm)
    
    async def revoke_permission(self, permission_id: str) -> bool:
        """Revoke a permission assignment."""
        result = await self.db.resource_permissions.delete_one({
            "_id": ObjectId(permission_id)
        })
        
        return result.deleted_count > 0


# Global RBAC service instance
_rbac_service: Optional[RBACService] = None


def get_rbac_service(db: AsyncIOMotorDatabase) -> RBACService:
    """Get or create global RBAC service instance."""
    global _rbac_service
    if _rbac_service is None:
        _rbac_service = RBACService(db)
    return _rbac_service