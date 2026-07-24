"""
Workflow template data models.
"""
from datetime import datetime
from typing import Optional, Dict, List, Any
from pydantic import BaseModel, Field
from bson import ObjectId


class WorkflowTemplateBase(BaseModel):
    """Base workflow template model."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[str] = Field(None, max_length=100)
    template_data: Dict[str, Any] = Field(..., description="Template workflow structure")
    tags: List[str] = Field(default_factory=list, description="Template tags")
    icon: Optional[str] = Field(None, max_length=100)
    is_public: bool = Field(True, description="Whether template is public")


class WorkflowTemplateCreate(WorkflowTemplateBase):
    """Model for creating a workflow template."""
    workspace_id: Optional[str] = Field(None, description="Workspace ID")


class WorkflowTemplateUpdate(BaseModel):
    """Model for updating a workflow template."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[str] = Field(None, max_length=100)
    template_data: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    icon: Optional[str] = Field(None, max_length=100)
    is_public: Optional[bool] = None


class WorkflowTemplate(WorkflowTemplateBase):
    """Workflow template model for API responses."""
    id: str = Field(alias="_id")
    workspace_id: Optional[str] = None
    created_by: str
    created_at: datetime
    updated_at: datetime

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "name": "Social Media Automation",
                "description": "Automate social media posting and engagement",
                "category": "marketing",
                "template_data": {
                    "nodes": [],
                    "edges": []
                },
                "tags": ["social", "marketing", "automation"],
                "icon": "📱",
                "is_public": True,
                "workspace_id": "507f1f77bcf86cd799439012",
                "created_by": "507f1f77bcf86cd799439013",
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2025-01-01T00:00:00Z"
            }
        }
    }


class WorkflowTemplateInDB(WorkflowTemplate):
    """Workflow template model as stored in database."""
    pass
