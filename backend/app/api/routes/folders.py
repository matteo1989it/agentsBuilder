"""
Folder management routes.

Provides CRUD operations for document folders.
"""
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId

from app.auth.dependencies import require_auth
from app.models.user import AuthenticatedUser
from app.utils.database import get_mongodb

from app.models.document import (
    Folder,
    FolderCreate,
    FolderUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/folders", tags=["folders"])


def folder_to_response(folder: dict) -> dict:
    """Convert MongoDB folder document to API response."""
    folder["_id"] = str(folder["_id"])
    if folder.get("parent_id"):
        folder["parent_id"] = str(folder["parent_id"])
    return folder


@router.get("", response_model=List[Folder])
async def list_folders(
    parent_id: Optional[str] = None,
    user: AuthenticatedUser = Depends(require_auth),
):
    """
    List folders for the organization.

    Optional filter by parent_id (None for root folders).
    """
    db = get_mongodb()

    query = {"org_id": user.org_id}
    if parent_id:
        query["parent_id"] = parent_id
    else:
        # Root folders have no parent
        query["parent_id"] = None

    folders = []
    async for folder in db.folders.find(query).sort("name", 1):
        # Get document count for this folder
        doc_count = await db.documents.count_documents({"folder_id": str(folder["_id"])})
        folder["document_count"] = doc_count
        folders.append(folder_to_response(folder))

    return folders


@router.get("/all", response_model=List[Folder])
async def list_all_folders(
    user: AuthenticatedUser = Depends(require_auth),
):
    """
    List all folders for the organization (flat list).

    Useful for folder selectors and tree building.
    """
    db = get_mongodb()

    folders = []
    async for folder in db.folders.find({"org_id": user.org_id}).sort("name", 1):
        doc_count = await db.documents.count_documents({"folder_id": str(folder["_id"])})
        folder["document_count"] = doc_count
        folders.append(folder_to_response(folder))

    return folders


@router.post("", response_model=Folder, status_code=status.HTTP_201_CREATED)
async def create_folder(
    folder_data: FolderCreate,
    user: AuthenticatedUser = Depends(require_auth),
):
    """Create a new folder."""
    db = get_mongodb()

    # Check if folder with same name exists at same level
    existing = await db.folders.find_one({
        "org_id": user.org_id,
        "name": folder_data.name,
        "parent_id": folder_data.parent_id
    })
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Folder '{folder_data.name}' already exists at this level"
        )

    # Validate parent folder exists if specified
    if folder_data.parent_id:
        parent = await db.folders.find_one({
            "_id": ObjectId(folder_data.parent_id),
            "org_id": user.org_id
        })
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent folder not found"
            )

    folder_doc = {
        "name": folder_data.name,
        "color": folder_data.color,
        "parent_id": folder_data.parent_id,
        "org_id": user.org_id,
        "created_at": datetime.utcnow(),
    }

    result = await db.folders.insert_one(folder_doc)
    folder_doc["_id"] = result.inserted_id
    folder_doc["document_count"] = 0

    logger.info(f"Created folder: {folder_data.name} (org: {user.org_id})")

    return folder_to_response(folder_doc)


@router.get("/{folder_id}", response_model=Folder)
async def get_folder(
    folder_id: str,
    user: AuthenticatedUser = Depends(require_auth),
):
    """Get a specific folder."""
    db = get_mongodb()

    folder = await db.folders.find_one({
        "_id": ObjectId(folder_id),
        "org_id": user.org_id
    })

    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )

    doc_count = await db.documents.count_documents({"folder_id": folder_id})
    folder["document_count"] = doc_count

    return folder_to_response(folder)


@router.put("/{folder_id}", response_model=Folder)
async def update_folder(
    folder_id: str,
    folder_update: FolderUpdate,
    user: AuthenticatedUser = Depends(require_auth),
):
    """Update a folder."""
    db = get_mongodb()

    folder = await db.folders.find_one({
        "_id": ObjectId(folder_id),
        "org_id": user.org_id
    })

    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )

    update_data = folder_update.model_dump(exclude_unset=True)

    # Check for name collision if renaming
    if "name" in update_data:
        existing = await db.folders.find_one({
            "org_id": user.org_id,
            "name": update_data["name"],
            "parent_id": folder.get("parent_id"),
            "_id": {"$ne": ObjectId(folder_id)}
        })
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Folder '{update_data['name']}' already exists at this level"
            )

    # Validate parent folder if changing
    if "parent_id" in update_data and update_data["parent_id"]:
        # Prevent circular reference
        if update_data["parent_id"] == folder_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Folder cannot be its own parent"
            )

        parent = await db.folders.find_one({
            "_id": ObjectId(update_data["parent_id"]),
            "org_id": user.org_id
        })
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent folder not found"
            )

    if update_data:
        await db.folders.update_one(
            {"_id": ObjectId(folder_id)},
            {"$set": update_data}
        )

    # Fetch updated folder
    folder = await db.folders.find_one({"_id": ObjectId(folder_id)})
    doc_count = await db.documents.count_documents({"folder_id": folder_id})
    folder["document_count"] = doc_count

    logger.info(f"Updated folder: {folder_id}")

    return folder_to_response(folder)


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: str,
    move_to_root: bool = True,
    user: AuthenticatedUser = Depends(require_auth),
):
    """
    Delete a folder.

    If move_to_root is True (default), documents and subfolders are moved to root.
    If False, deletion fails if folder has contents.
    """
    db = get_mongodb()

    folder = await db.folders.find_one({
        "_id": ObjectId(folder_id),
        "org_id": user.org_id
    })

    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )

    # Check for contents
    doc_count = await db.documents.count_documents({"folder_id": folder_id})
    subfolder_count = await db.folders.count_documents({"parent_id": folder_id})

    if (doc_count > 0 or subfolder_count > 0) and not move_to_root:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Folder has {doc_count} documents and {subfolder_count} subfolders. Set move_to_root=true to move them."
        )

    # Move documents to root
    if doc_count > 0:
        await db.documents.update_many(
            {"folder_id": folder_id},
            {"$set": {"folder_id": None}}
        )
        logger.info(f"Moved {doc_count} documents to root")

    # Move subfolders to root
    if subfolder_count > 0:
        await db.folders.update_many(
            {"parent_id": folder_id},
            {"$set": {"parent_id": None}}
        )
        logger.info(f"Moved {subfolder_count} subfolders to root")

    # Delete the folder
    await db.folders.delete_one({"_id": ObjectId(folder_id)})

    logger.info(f"Deleted folder: {folder_id}")

    return None


@router.get("/{folder_id}/path", response_model=List[Folder])
async def get_folder_path(
    folder_id: str,
    user: AuthenticatedUser = Depends(require_auth),
):
    """
    Get the full path (breadcrumb) from root to this folder.

    Returns list of folders from root to target folder.
    """
    db = get_mongodb()

    path = []
    current_id = folder_id

    # Walk up the tree
    while current_id:
        folder = await db.folders.find_one({
            "_id": ObjectId(current_id),
            "org_id": user.org_id
        })

        if not folder:
            break

        doc_count = await db.documents.count_documents({"folder_id": current_id})
        folder["document_count"] = doc_count
        path.insert(0, folder_to_response(folder))

        current_id = folder.get("parent_id")

    return path
