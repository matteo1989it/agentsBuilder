"""
Document data models.

Schema based on CLAUDE.md specification:
- agent_id: Agent this document belongs to
- filename: Original filename
- file_type: "pdf" | "docx" | "txt"
- storage_path: Path to stored file
- metadata: Additional document metadata
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from bson import ObjectId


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


class DocumentUpdate(BaseModel):
    """Model for updating a document."""
    filename: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class Document(DocumentBase):
    """Document model for API responses."""
    id: str = Field(alias="_id")
    agent_id: str
    storage_path: str
    size_bytes: int
    uploaded_at: datetime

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
                "metadata": {
                    "description": "Product catalog for Q1 2025",
                    "tags": ["products", "pricing"]
                }
            }
        }
    }


class DocumentInDB(Document):
    """Document model as stored in database."""
    pass
