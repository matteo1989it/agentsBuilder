"""
Variable resolution service.

Implements the 6-scope variable resolution hierarchy:
1. Context (highest priority)
2. Session
3. User
4. Agent
5. Organization
6. System (lowest priority)

Loads variables from MongoDB and resolves in priority order.
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import re

from app.variables.types import VariableScope, VariableContext, RESOLUTION_ORDER
from app.variables.types import VariableSchema
from app.variables.system_variables import get_system_variables_for_conversation
from app.config import settings

logger = logging.getLogger(__name__)


class VariableService:
    """Service for managing and resolving variables across all scopes."""

    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize variable service.

        Args:
            db: MongoDB database instance
        """
        self.db = db

    async def build_context(
        self,
        org_id: str,
        agent_id: str,
        user_id: str,
        conversation_id: Optional[str] = None,
        runtime_context: Optional[Dict[str, Any]] = None
    ) -> VariableContext:
        """
        Build complete variable context by loading from all scopes.

        Args:
            org_id: Organization ID
            agent_id: Agent ID
            user_id: User ID
            conversation_id: Conversation ID (optional, for session variables)
            runtime_context: Runtime context variables (optional)

        Returns:
            VariableContext with all scopes populated
        """
        context = VariableContext()

        # 1. System variables (always available)
        context.system = get_system_variables_for_conversation(
            conversation_id=conversation_id or "new",
            user_id=user_id,
            agent_id=agent_id,
            org_id=org_id
        )

        # 2. Organization variables
        org_vars = await self.db.organization_variables.find_one(
            {"org_id": ObjectId(org_id)}
        )
        if org_vars and "variables" in org_vars:
            context.organization = org_vars["variables"]
        else:
            context.organization = {}

        # 3. Agent variables
        agent_vars = await self.db.agent_variables.find_one(
            {"agent_id": ObjectId(agent_id)}
        )
        if agent_vars and "variables" in agent_vars:
            context.agent = agent_vars["variables"]
        else:
            # Also check agent document for inline variables
            agent = await self.db.agents.find_one({"_id": ObjectId(agent_id)})
            if agent and "agent_variables" in agent:
                context.agent = agent["agent_variables"]
            else:
                context.agent = {}

        # 4. User variables
        user_vars = await self.db.user_variables.find_one(
            {"user_id": ObjectId(user_id)}
        )
        if user_vars and "variables" in user_vars:
            context.user = user_vars["variables"]
        else:
            # Also include user profile data
            user = await self.db.users.find_one({"_id": ObjectId(user_id)})
            if user:
                context.user = {
                    "name": user.get("name", ""),
                    "email": user.get("email", ""),
                    "role": user.get("role", "user"),
                    **user.get("profile_mappings", {})
                }
            else:
                context.user = {}

        # 5. Session variables (if conversation_id provided)
        if conversation_id:
            session_vars = await self.db.session_variables.find_one(
                {"conversation_id": ObjectId(conversation_id)}
            )
            if session_vars and "variables" in session_vars:
                context.session = session_vars["variables"]
            else:
                context.session = {}
        else:
            context.session = {}

        # 6. Runtime context (highest priority)
        context.context = runtime_context or {}

        logger.debug(f"Built variable context for agent={agent_id}, user={user_id}")
        return context

    def resolve_variable(
        self,
        key: str,
        context: VariableContext,
        default: Optional[Any] = None
    ) -> Any:
        """
        Resolve a variable from context using scope hierarchy.

        Args:
            key: Variable key (e.g., "user.name" or "name" with scope inference)
            context: Variable context
            default: Default value if variable not found

        Returns:
            Resolved variable value or default
        """
        # Parse key (might have scope prefix like "user.name")
        if "." in key:
            parts = key.split(".", 1)
            scope_str = parts[0]
            var_name = parts[1]

            # Check if first part is a valid scope
            try:
                scope = VariableScope(scope_str)
                scope_dict = context.get_scope_dict(scope)
                return scope_dict.get(var_name, default)
            except ValueError:
                # Not a scope prefix, treat whole key as variable name
                var_name = key
        else:
            var_name = key

        # Search through scopes in priority order
        for scope in RESOLUTION_ORDER:
            scope_dict = context.get_scope_dict(scope)
            if var_name in scope_dict:
                value = scope_dict[var_name]
                logger.debug(f"Resolved '{var_name}' from {scope.value}: {value}")
                return value

        # Not found in any scope
        logger.debug(f"Variable '{key}' not found, using default: {default}")
        return default

    def resolve_all(
        self,
        context: VariableContext,
        flatten: bool = True
    ) -> Dict[str, Any]:
        """
        Resolve all variables from context.

        Args:
            context: Variable context
            flatten: If True, return flat dict with scope prefixes

        Returns:
            Dictionary of all resolved variables
        """
        if flatten:
            return context.to_flat_dict()
        else:
            return {
                "system": context.system,
                "organization": context.organization,
                "agent": context.agent,
                "user": context.user,
                "session": context.session,
                "context": context.context,
            }

    async def update_variables(
        self,
        scope: VariableScope,
        scope_id: str,
        variables: Dict[str, Any],
        merge: bool = True,
        updated_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update variables for a specific scope.

        Args:
            scope: Variable scope
            scope_id: ID for the scope (org_id, agent_id, user_id, conversation_id)
            variables: Variables to update
            merge: If True, merge with existing; if False, replace

        Returns:
            Updated variables
        """
        # Determine collection and query based on scope
        if scope == VariableScope.ORGANIZATION:
            collection = self.db.organization_variables
            query = {"org_id": ObjectId(scope_id)}
        elif scope == VariableScope.AGENT:
            collection = self.db.agent_variables
            query = {"agent_id": ObjectId(scope_id)}
        elif scope == VariableScope.USER:
            collection = self.db.user_variables
            query = {"user_id": ObjectId(scope_id)}
        elif scope == VariableScope.SESSION:
            collection = self.db.session_variables
            query = {"conversation_id": ObjectId(scope_id)}
        else:
            raise ValueError(f"Cannot update {scope.value} variables (read-only)")

        # Check if document exists
        existing = await collection.find_one(query)

        if merge and existing:
            # Merge with existing variables
            current_vars = existing.get("variables", {})
            current_vars.update(variables)
            updated_vars = current_vars
        else:
            # Replace variables
            updated_vars = variables

        # Validate variables against schema definitions
        await self._validate_variables(scope, scope_id, updated_vars)

        # Prepare update document
        update_doc = {
            "variables": updated_vars,
            "updated_at": datetime.utcnow()
        }

        # Add expires_at for session variables
        if scope == VariableScope.SESSION:
            ttl_hours = settings.SESSION_TTL_HOURS
            update_doc["expires_at"] = datetime.utcnow() + timedelta(hours=ttl_hours)

        # Upsert
        if existing:
            await collection.update_one(query, {"$set": update_doc})
        else:
            insert_doc = {**query, **update_doc, "created_at": datetime.utcnow()}
            await collection.insert_one(insert_doc)

        # Record history
        await self._record_history(scope, scope_id, existing.get("variables", {}) if existing else {}, updated_vars, updated_by)

        logger.info(f"Updated {scope.value} variables for {scope_id}")
        return updated_vars

    async def _load_schemas(self, scope: VariableScope, scope_id: str) -> Dict[str, VariableSchema]:
        """Load variable schemas for a scope."""
        doc = await self.db.variable_definitions.find_one({
            "scope": scope.value,
            "scope_id": scope_id
        })

        schemas = {}
        for schema in (doc or {}).get("schemas", []):
            try:
                schema_obj = VariableSchema(**schema)
                schemas[schema_obj.key] = schema_obj
            except Exception:
                continue

        return schemas

    async def _validate_variables(self, scope: VariableScope, scope_id: str, variables: Dict[str, Any]) -> None:
        """Validate variables against stored schemas."""
        schemas = await self._load_schemas(scope, scope_id)
        if not schemas:
            return

        errors = []
        for key, schema in schemas.items():
            if schema.required and key not in variables:
                errors.append(f"Missing required variable: {key}")
                continue

            if key not in variables:
                continue

            value = variables.get(key)
            expected = schema.data_type

            if expected == "string" and not isinstance(value, str):
                errors.append(f"Variable '{key}' must be a string")
            elif expected == "number" and not isinstance(value, (int, float)):
                errors.append(f"Variable '{key}' must be a number")
            elif expected == "boolean" and not isinstance(value, bool):
                errors.append(f"Variable '{key}' must be a boolean")
            elif expected == "object" and not isinstance(value, dict):
                errors.append(f"Variable '{key}' must be an object")
            elif expected == "array" and not isinstance(value, list):
                errors.append(f"Variable '{key}' must be an array")

            if schema.allowed_values and value not in schema.allowed_values:
                errors.append(f"Variable '{key}' must be one of {schema.allowed_values}")

            if schema.pattern and isinstance(value, str):
                if not re.match(schema.pattern, value):
                    errors.append(f"Variable '{key}' does not match required pattern")

            if schema.minimum is not None and isinstance(value, (int, float)) and value < schema.minimum:
                errors.append(f"Variable '{key}' must be >= {schema.minimum}")
            if schema.maximum is not None and isinstance(value, (int, float)) and value > schema.maximum:
                errors.append(f"Variable '{key}' must be <= {schema.maximum}")

        if errors:
            raise ValueError("; ".join(errors))

    async def _record_history(
        self,
        scope: VariableScope,
        scope_id: str,
        existing: Dict[str, Any],
        updated: Dict[str, Any],
        updated_by: Optional[str] = None
    ) -> None:
        """Record variable history changes."""
        changes = []
        all_keys = set(existing.keys()) | set(updated.keys())
        for key in all_keys:
            old_value = existing.get(key)
            new_value = updated.get(key)
            if old_value != new_value:
                changes.append({
                    "scope": scope.value,
                    "scope_id": scope_id,
                    "key": key,
                    "old_value": old_value,
                    "new_value": new_value,
                    "updated_by": updated_by,
                    "updated_at": datetime.utcnow()
                })

        if changes:
            await self.db.variable_history.insert_many(changes)

    async def get_variables(
        self,
        scope: VariableScope,
        scope_id: str
    ) -> Dict[str, Any]:
        """
        Get variables for a specific scope.

        Args:
            scope: Variable scope
            scope_id: ID for the scope

        Returns:
            Variables dictionary
        """
        if scope == VariableScope.SYSTEM:
            # System variables are dynamic
            return get_system_variables_for_conversation(
                conversation_id="",
                user_id=scope_id,
                agent_id="",
                org_id=""
            )

        # Determine collection and query
        if scope == VariableScope.ORGANIZATION:
            collection = self.db.organization_variables
            query = {"org_id": ObjectId(scope_id)}
        elif scope == VariableScope.AGENT:
            collection = self.db.agent_variables
            query = {"agent_id": ObjectId(scope_id)}
        elif scope == VariableScope.USER:
            collection = self.db.user_variables
            query = {"user_id": ObjectId(scope_id)}
        elif scope == VariableScope.SESSION:
            collection = self.db.session_variables
            query = {"conversation_id": ObjectId(scope_id)}
        else:
            return {}

        # Fetch variables
        doc = await collection.find_one(query)
        if doc and "variables" in doc:
            return doc["variables"]
        return {}

    async def delete_session_variables(self, conversation_id: str):
        """
        Delete session variables for a conversation.

        Args:
            conversation_id: Conversation ID
        """
        await self.db.session_variables.delete_one(
            {"conversation_id": ObjectId(conversation_id)}
        )
        logger.info(f"Deleted session variables for conversation {conversation_id}")

    async def validate_required_variables(
        self,
        agent_id: str,
        context: VariableContext
    ) -> tuple[bool, list[str]]:
        """
        Validate that all required variables for an agent are present.

        Args:
            agent_id: Agent ID
            context: Variable context

        Returns:
            Tuple of (is_valid, missing_variables)
        """
        # Get agent
        agent = await self.db.agents.find_one({"_id": ObjectId(agent_id)})
        if not agent:
            return False, ["Agent not found"]

        # Check required user variables
        required_vars = agent.get("required_user_variables", [])
        missing = []

        for var in required_vars:
            # Try to resolve variable
            value = self.resolve_variable(var, context)
            if value is None:
                missing.append(var)

        is_valid = len(missing) == 0
        return is_valid, missing
