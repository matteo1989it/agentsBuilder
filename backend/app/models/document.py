"""
Document and Folder data models.

Schema based on CLAUDE.md specification:
- agent_id: Agent this document belongs to
- filename: Original filename
- file_type: "pdf" | "docx" | "txt" | "xlsx" | "csv"
- storage_path: Path to stored file
- folder_id: Optional folder for organization
- tags: List of tags with name and color
- is_favorite: Mark as favorite for quick access
- metadata: Additional document metadata
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from bson import ObjectId


# =============================================================================
# Tag Model
# =============================================================================

class DocumentTag(BaseModel):
    """Tag for document categorization."""
    name: str = Field(..., min_length=1, max_length=50, description="Tag name")
    color: str = Field(
        default="#6b7280",
        pattern="^#[0-9a-fA-F]{6}$",
        description="Tag color in hex format"
    )

    model_config = {
        "json_schema_extra": {
            "example": {"name": "important", "color": "#ef4444"}
        }
    }


# =============================================================================
# Folder Models
# =============================================================================

class FolderBase(BaseModel):
    """Base folder model."""
    name: str = Field(..., min_length=1, max_length=100, description="Folder name")
    color: str = Field(
        default="#6b7280",
        pattern="^#[0-9a-fA-F]{6}$",
        description="Folder color in hex format"
    )
    parent_id: Optional[str] = Field(None, description="Parent folder ID for nesting")


class FolderCreate(FolderBase):
    """Model for creating a new folder."""
    org_id: str = Field(..., description="Organization ID")


class FolderUpdate(BaseModel):
    """Model for updating a folder."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    color: Optional[str] = Field(None, pattern="^#[0-9a-fA-F]{6}$")
    parent_id: Optional[str] = None


class Folder(FolderBase):
    """Folder model for API responses."""
    id: str = Field(alias="_id")
    org_id: str
    created_at: datetime
    document_count: int = Field(default=0, description="Number of documents in folder")

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "507f1f77bcf86cd799439020",
                "org_id": "507f1f77bcf86cd799439001",
                "name": "Marketing Materials",
                "color": "#3b82f6",
                "parent_id": None,
                "created_at": "2025-01-10T12:00:00Z",
                "document_count": 5
            }
        }
    }


# =============================================================================
# Document Models
# =============================================================================

class DocumentBase(BaseModel):
    """Base document model."""
    filename: str = Field(..., description="Original filename")
    file_type: str = Field(..., pattern="^(pdf|docx|txt|xlsx|csv)$", description="Document file type")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class DocumentCreate(DocumentBase):
    """Model for creating a new document."""
    agent_id: str = Field(..., description="Agent ID this document belongs to")
    storage_path: str = Field(..., description="Path where file is stored")
    size_bytes: int = Field(..., ge=0, description="File size in bytes")
    folder_id: Optional[str] = Field(None, description="Folder ID for organization")
    tags: List[DocumentTag] = Field(default_factory=list, description="Document tags")
    is_favorite: bool = Field(default=False, description="Mark as favorite")


class DocumentUpdate(BaseModel):
    """Model for updating a document."""
    filename: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    folder_id: Optional[str] = None
    tags: Optional[List[DocumentTag]] = None
    is_favorite: Optional[bool] = None


class DocumentMove(BaseModel):
    """Model for moving documents to a folder."""
    document_ids: List[str] = Field(..., min_length=1, description="Document IDs to move")
    folder_id: Optional[str] = Field(None, description="Target folder ID (None for root)")


class DocumentBulkTag(BaseModel):
    """Model for bulk tagging documents."""
    document_ids: List[str] = Field(..., min_length=1, description="Document IDs to tag")
    tags: List[DocumentTag] = Field(..., description="Tags to apply")
    mode: str = Field(
        default="add",
        pattern="^(add|replace|remove)$",
        description="Tag mode: add, replace, or remove"
    )


class Document(DocumentBase):
    """Document model for API responses."""
    id: str = Field(alias="_id")
    agent_id: str
    storage_path: str
    size_bytes: int
    uploaded_at: datetime
    folder_id: Optional[str] = None
    tags: List[DocumentTag] = Field(default_factory=list)
    is_favorite: bool = Field(default=False)

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "agent_id": "507f1f77bcf86cd799439012",
                "filename": "product_catalog.pdf",
                "file_type": "pdf",
                "storage_path": "/app/uploads/507f1f77bcf86cd799439011_product_catalog.pdf",
                "size_bytes": 1048576,
                "uploaded_at": "2025-01-10T12:00:00Z",
                "folder_id": "507f1f77bcf86cd799439020",
                "tags": [
                    {"name": "products", "color": "#3b82f6"},
                    {"name": "pricing", "color": "#10b981"}
                ],
                "is_favorite": True,
                "metadata": {
                    "description": "Product catalog for Q1 2025"
                }
            }
        }
    }


class DocumentInDB(Document):
    """Document model as stored in database."""
    pass
