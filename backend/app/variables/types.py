"""
Variable type definitions.

Variable Scopes (in resolution order):
1. System - Built-in platform variables (dates, IDs, etc.)
2. Organization - Org-wide settings (branding, business hours)
3. Agent - Agent-specific defaults (specialty, response style)
4. User - User profile data (name, preferences, social profiles)
5. Session - Temporary conversation state (TTL: 24h)
6. Context - Runtime dynamic variables
"""
from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class VariableScope(str, Enum):
    """Variable scope enumeration in resolution order (highest to lowest priority)."""
    CONTEXT = "context"      # Highest priority - runtime variables
    SESSION = "session"      # Conversation-scoped temporary variables
    USER = "user"           # User-specific variables
    AGENT = "agent"         # Agent-specific variables
    ORGANIZATION = "organization"  # Organization-wide variables
    SYSTEM = "system"       # Lowest priority - built-in variables


# Resolution order: CONTEXT → SESSION → USER → AGENT → ORGANIZATION → SYSTEM
RESOLUTION_ORDER = [
    VariableScope.CONTEXT,
    VariableScope.SESSION,
    VariableScope.USER,
    VariableScope.AGENT,
    VariableScope.ORGANIZATION,
    VariableScope.SYSTEM,
]


class VariableDefinition(BaseModel):
    """Definition of a variable with metadata."""
    key: str = Field(..., description="Variable key (without scope prefix)")
    value: Any = Field(..., description="Variable value")
    scope: VariableScope = Field(..., description="Variable scope")
    description: Optional[str] = Field(None, description="Variable description")
    is_secret: bool = Field(default=False, description="Whether variable is sensitive")
    is_required: bool = Field(default=False, description="Whether variable is required")


class VariableSchema(BaseModel):
    """Schema for validating variables."""
    key: str = Field(..., description="Variable key (without scope prefix)")
    data_type: str = Field(default="string", description="Expected data type")
    required: bool = Field(default=False, description="Whether variable is required")
    allowed_values: Optional[list[Any]] = Field(default=None, description="Allowed values")
    pattern: Optional[str] = Field(default=None, description="Regex pattern for strings")
    minimum: Optional[float] = Field(default=None, description="Minimum numeric value")
    maximum: Optional[float] = Field(default=None, description="Maximum numeric value")
    description: Optional[str] = Field(default=None, description="Variable description")


class VariableContext(BaseModel):
    """Context containing all variable scopes for resolution."""
    system: Dict[str, Any] = Field(default_factory=dict)
    organization: Dict[str, Any] = Field(default_factory=dict)
    agent: Dict[str, Any] = Field(default_factory=dict)
    user: Dict[str, Any] = Field(default_factory=dict)
    session: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)

    def get_scope_dict(self, scope: VariableScope) -> Dict[str, Any]:
        """Get dictionary for a specific scope."""
        return getattr(self, scope.value)

    def set_scope_dict(self, scope: VariableScope, variables: Dict[str, Any]):
        """Set dictionary for a specific scope."""
        setattr(self, scope.value, variables)

    def to_flat_dict(self) -> Dict[str, Any]:
        """
        Flatten all scopes into a single dictionary with prefixed keys.

        Returns:
            Dictionary with keys like 'system.current_date', 'user.name', etc.
        """
        flat = {}
        for scope in RESOLUTION_ORDER:
            scope_dict = self.get_scope_dict(scope)
            for key, value in scope_dict.items():
                flat[f"{scope.value}.{key}"] = value
        return flat
