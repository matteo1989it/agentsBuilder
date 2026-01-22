"""
Workflow template CRUD operations using MongoDB.
"""
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime

from app.models.workflow_template import WorkflowTemplateCreate, WorkflowTemplateUpdate, WorkflowTemplateInDB


class WorkflowTemplateCRUD:
    """CRUD operations for workflow templates."""

    async def get(
        self,
        db: AsyncIOMotorDatabase,
        template_id: str,
    ) -> Optional[WorkflowTemplateInDB]:
        """Get a workflow template by ID."""
        try:
            obj_id = ObjectId(template_id)
        except:
            return None
            
        doc = await db.workflow_templates.find_one({"_id": obj_id})
        if doc:
            doc["_id"] = str(doc["_id"])
            return WorkflowTemplateInDB(**doc)
        return None

    async def get_by_workspace(
        self,
        db: AsyncIOMotorDatabase,
        workspace_id: Optional[str],
        skip: int = 0,
        limit: int = 100,
    ) -> List[WorkflowTemplateInDB]:
        """Get templates for a workspace (includes public templates)."""
        query = {"is_public": True}
        if workspace_id:
            query = {
                "$or": [
                    {"workspace_id": workspace_id},
                    {"is_public": True}
                ]
            }
        
        cursor = (
            db.workflow_templates
            .find(query)
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )
        
        templates = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            templates.append(WorkflowTemplateInDB(**doc))
        return templates

    async def get_public(
        self,
        db: AsyncIOMotorDatabase,
        skip: int = 0,
        limit: int = 100,
    ) -> List[WorkflowTemplateInDB]:
        """Get all public templates."""
        cursor = (
            db.workflow_templates
            .find({"is_public": True})
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )
        
        templates = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            templates.append(WorkflowTemplateInDB(**doc))
        return templates

    async def get_by_category(
        self,
        db: AsyncIOMotorDatabase,
        category: str,
        skip: int = 0,
        limit: int = 100,
    ) -> List[WorkflowTemplateInDB]:
        """Get templates by category."""
        cursor = (
            db.workflow_templates
            .find({"category": category})
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )
        
        templates = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            templates.append(WorkflowTemplateInDB(**doc))
        return templates

    async def create(
        self,
        db: AsyncIOMotorDatabase,
        *,
        name: str,
        description: Optional[str],
        category: Optional[str],
        template_data: dict,
        tags: Optional[List[str]],
        icon: Optional[str],
        is_public: bool,
        workspace_id: Optional[str],
        created_by: str,
    ) -> WorkflowTemplateInDB:
        """Create a new workflow template."""
        now = datetime.utcnow()
        template_doc = {
            "name": name,
            "description": description,
            "category": category,
            "template_data": template_data,
            "tags": tags or [],
            "icon": icon,
            "is_public": is_public,
            "workspace_id": workspace_id,
            "created_by": created_by,
            "created_at": now,
            "updated_at": now,
        }
        
        result = await db.workflow_templates.insert_one(template_doc)
        template_doc["_id"] = str(result.inserted_id)
        return WorkflowTemplateInDB(**template_doc)

    async def update(
        self,
        db: AsyncIOMotorDatabase,
        *,
        template_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        template_data: Optional[dict] = None,
        tags: Optional[List[str]] = None,
        icon: Optional[str] = None,
        is_public: Optional[bool] = None,
    ) -> Optional[WorkflowTemplateInDB]:
        """Update a workflow template."""
        update_data = {}
        if name is not None:
            update_data["name"] = name
        if description is not None:
            update_data["description"] = description
        if category is not None:
            update_data["category"] = category
        if template_data is not None:
            update_data["template_data"] = template_data
        if tags is not None:
            update_data["tags"] = tags
        if icon is not None:
            update_data["icon"] = icon
        if is_public is not None:
            update_data["is_public"] = is_public
        
        if update_data:
            update_data["updated_at"] = datetime.utcnow()
            
            try:
                obj_id = ObjectId(template_id)
            except:
                return None
                
            await db.workflow_templates.update_one(
                {"_id": obj_id},
                {"$set": update_data}
            )
        
        return await self.get(db, template_id)

    async def delete(
        self,
        db: AsyncIOMotorDatabase,
        template_id: str,
    ) -> bool:
        """Delete a workflow template."""
        try:
            obj_id = ObjectId(template_id)
        except:
            return False
            
        result = await db.workflow_templates.delete_one({"_id": obj_id})
        return result.deleted_count > 0


workflow_template_crud = WorkflowTemplateCRUD()
