"""
Document management API endpoints.

CRUD operations for documents:
- GET /api/documents: List accessible documents
- POST /api/documents: Upload document and trigger RAG processing
- GET /api/documents/{id}: Get document details
- DELETE /api/documents/{id}: Delete document and remove from vector store
"""
import os
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.models.document import (
    Document,
    DocumentCreate,
    DocumentUpdate,
    DocumentMove,
    DocumentBulkTag,
    DocumentTag,
)
from app.auth.dependencies import require_auth, require_admin
from app.utils.database import get_mongodb
from app.config import settings
from app.rag.service import get_rag_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])

# Allowed file extensions
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_FILE_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


def serialize_document(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert ObjectId fields to strings for JSON serialization."""
    doc["_id"] = str(doc["_id"])
    doc["agent_id"] = str(doc["agent_id"])
    return doc


def get_file_extension(filename: str) -> str:
    """Extract file extension from filename."""
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def validate_file_type(filename: str) -> str:
    """
    Validate file type and return normalized extension.

    Args:
        filename: Original filename

    Returns:
        Normalized file extension (pdf, docx, txt)

    Raises:
        HTTPException: If file type not allowed
    """
    ext = get_file_extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type .{ext} not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    return ext


@router.get("", response_model=List[Document])
async def list_documents(
    agent_id: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List all documents accessible by the current user.

    Admin users see all documents in their organization.
    Regular users see only documents for agents they have access to.

    Args:
        agent_id: Optional filter by specific agent
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        List of accessible documents
    """
    # Build base query
    query = {}

    # Filter by agent if specified
    if agent_id:
        try:
            agent_oid = ObjectId(agent_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent ID format"
            )

        # Verify user has access to this agent
        agent = await db.agents.find_one({"_id": agent_oid})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found"
            )

        # Check access
        if current_user["role"] != "admin":
            if agent_id not in current_user.get("agent_access", []):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this agent"
                )

        query["agent_id"] = agent_oid
    else:
        # Get all accessible agent IDs
        if current_user["role"] == "admin":
            # Admin: get all agents in org
            org_agents = await db.agents.find(
                {"org_id": ObjectId(current_user["org_id"])}
            ).to_list(length=1000)
            agent_ids = [agent["_id"] for agent in org_agents]
        else:
            # Regular user: only assigned agents
            agent_ids = [ObjectId(aid) for aid in current_user.get("agent_access", [])]

        query["agent_id"] = {"$in": agent_ids}

    documents = await db.documents.find(query).sort("uploaded_at", -1).to_list(length=1000)
    return [serialize_document(doc) for doc in documents]


@router.post("", response_model=Document, status_code=status.HTTP_201_CREATED)
async def upload_document(
    agent_id: str = Form(...),
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Upload a document and trigger RAG processing.

    Steps:
    1. Validate file type and size
    2. Check user has access to agent
    3. Save file to storage
    4. Create document record in MongoDB
    5. Trigger RAG processing (chunking, embedding, indexing)
    6. Update agent's document_ids array

    Args:
        agent_id: Agent ID to attach document to
        file: Uploaded file
        description: Optional document description
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Created document with metadata

    Raises:
        HTTPException: If validation fails or processing errors occur
    """
    # Verify agent exists and user has access
    try:
        agent_oid = ObjectId(agent_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid agent ID format"
        )

    agent = await db.agents.find_one({"_id": agent_oid})
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    # Check access (admin or has agent access)
    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this agent"
            )

    # Ensure agent belongs to user's org
    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot upload document to agent from different organization"
        )

    # Validate file type
    file_type = validate_file_type(file.filename)

    # Read file content and check size
    file_content = await file.read()
    file_size = len(file_content)

    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB"
        )

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is empty"
        )

    # Create document ID
    document_id = str(ObjectId())

    # Generate storage path: {upload_dir}/{document_id}_{filename}
    safe_filename = file.filename.replace("/", "_").replace("\\", "_")
    storage_filename = f"{document_id}_{safe_filename}"
    storage_path = os.path.join(settings.UPLOAD_DIR, storage_filename)

    # Ensure upload directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Save file to storage
    try:
        with open(storage_path, "wb") as f:
            f.write(file_content)
        logger.info(f"File saved to {storage_path}")
    except Exception as e:
        logger.error(f"Failed to save file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save file"
        )

    # Create document record
    metadata = {}
    if description:
        metadata["description"] = description

    document_dict = {
        "_id": ObjectId(document_id),
        "agent_id": agent_oid,
        "filename": file.filename,
        "file_type": file_type,
        "storage_path": storage_path,
        "size_bytes": file_size,
        "uploaded_at": datetime.utcnow(),
        "metadata": metadata
    }

    try:
        await db.documents.insert_one(document_dict)
        logger.info(f"Document record created: {document_id}")
    except Exception as e:
        # Cleanup file if database insert fails
        try:
            os.remove(storage_path)
        except:
            pass
        logger.error(f"Failed to create document record: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create document record"
        )

    # Trigger RAG processing (async - don't wait for completion)
    try:
        rag_service = get_rag_service()
        logger.info(f"Starting RAG processing for document {document_id}")

        # Process document: chunk → embed → store in Qdrant
        await rag_service.process_document(
            file_path=storage_path,
            document_id=document_id,
            agent_id=agent_id,
            file_type=file_type
        )

        logger.info(f"RAG processing completed for document {document_id}")
    except Exception as e:
        logger.error(f"RAG processing failed for document {document_id}: {e}")
        # Don't fail the request - document is saved, RAG can be retried
        # Mark in metadata that RAG processing failed
        await db.documents.update_one(
            {"_id": ObjectId(document_id)},
            {"$set": {"metadata.rag_error": str(e)}}
        )

    # Update agent's document_ids array
    await db.agents.update_one(
        {"_id": agent_oid},
        {"$addToSet": {"document_ids": ObjectId(document_id)}}
    )

    logger.info(f"Document {document_id} attached to agent {agent_id}")

    # Fetch created document
    created_document = await db.documents.find_one({"_id": ObjectId(document_id)})
    return serialize_document(created_document)


@router.get("/{document_id}", response_model=Document)
async def get_document(
    document_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get document details.

    Args:
        document_id: Document ID
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Document with metadata

    Raises:
        HTTPException: If document not found or access denied
    """
    try:
        doc_oid = ObjectId(document_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID format"
        )

    document = await db.documents.find_one({"_id": doc_oid})
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check access via agent
    agent_id = str(document["agent_id"])
    agent = await db.agents.find_one({"_id": document["agent_id"]})

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated agent not found"
        )

    # Check user has access to agent
    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this document"
            )

    # Ensure agent belongs to user's org
    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document"
        )

    return serialize_document(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Delete a document and remove from vector store.

    Steps:
    1. Verify user has access
    2. Delete from Qdrant vector store
    3. Delete file from storage
    4. Remove from agent's document_ids
    5. Delete document record from MongoDB

    Args:
        document_id: Document ID
        current_user: Authenticated user
        db: MongoDB database

    Raises:
        HTTPException: If document not found or access denied
    """
    try:
        doc_oid = ObjectId(document_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID format"
        )

    document = await db.documents.find_one({"_id": doc_oid})
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check access via agent
    agent_id = str(document["agent_id"])
    agent = await db.agents.find_one({"_id": document["agent_id"]})

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated agent not found"
        )

    # Check user has access (admin or agent access)
    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to delete this document"
            )

    # Ensure agent belongs to user's org
    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete document from different organization"
        )

    # Delete from Qdrant vector store
    try:
        rag_service = get_rag_service()
        await rag_service.delete_document(agent_id, document_id)
        logger.info(f"Deleted document {document_id} from vector store")
    except Exception as e:
        logger.error(f"Failed to delete from vector store: {e}")
        # Continue with deletion even if vector store cleanup fails

    # Delete file from storage
    storage_path = document.get("storage_path")
    if storage_path and os.path.exists(storage_path):
        try:
            os.remove(storage_path)
            logger.info(f"Deleted file: {storage_path}")
        except Exception as e:
            logger.error(f"Failed to delete file {storage_path}: {e}")
            # Continue with deletion even if file cleanup fails

    # Remove from agent's document_ids
    await db.agents.update_one(
        {"_id": document["agent_id"]},
        {"$pull": {"document_ids": doc_oid}}
    )

    # Delete document record
    await db.documents.delete_one({"_id": doc_oid})

    logger.info(f"Document deleted: {document['filename']} by {current_user['email']}")


@router.put("/{document_id}", response_model=Document)
async def update_document(
    document_id: str,
    update_data: DocumentUpdate,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update a document's metadata, folder, tags, or favorite status.

    Args:
        document_id: Document ID
        update_data: Fields to update
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Updated document
    """
    try:
        doc_oid = ObjectId(document_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID format"
        )

    document = await db.documents.find_one({"_id": doc_oid})
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check access via agent
    agent_id = str(document["agent_id"])
    agent = await db.agents.find_one({"_id": document["agent_id"]})

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated agent not found"
        )

    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this document"
            )

    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document"
        )

    # Build update dict
    update_dict = update_data.model_dump(exclude_unset=True)

    # Convert tags to dict format for MongoDB
    if "tags" in update_dict and update_dict["tags"]:
        update_dict["tags"] = [tag.model_dump() if hasattr(tag, 'model_dump') else tag for tag in update_dict["tags"]]

    if update_dict:
        await db.documents.update_one(
            {"_id": doc_oid},
            {"$set": update_dict}
        )

    updated_doc = await db.documents.find_one({"_id": doc_oid})
    return serialize_document(updated_doc)


@router.put("/{document_id}/favorite", response_model=Document)
async def toggle_favorite(
    document_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Toggle document favorite status.

    Args:
        document_id: Document ID
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Updated document
    """
    try:
        doc_oid = ObjectId(document_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID format"
        )

    document = await db.documents.find_one({"_id": doc_oid})
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check access
    agent_id = str(document["agent_id"])
    agent = await db.agents.find_one({"_id": document["agent_id"]})

    if not agent or str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )

    # Toggle favorite
    new_value = not document.get("is_favorite", False)
    await db.documents.update_one(
        {"_id": doc_oid},
        {"$set": {"is_favorite": new_value}}
    )

    updated_doc = await db.documents.find_one({"_id": doc_oid})
    return serialize_document(updated_doc)


@router.post("/move", response_model=List[Document])
async def move_documents(
    move_data: DocumentMove,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Move multiple documents to a folder.

    Args:
        move_data: Document IDs and target folder
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        List of updated documents
    """
    # Validate folder exists (if not moving to root)
    if move_data.folder_id:
        folder = await db.folders.find_one({
            "_id": ObjectId(move_data.folder_id),
            "org_id": current_user["org_id"]
        })
        if not folder:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target folder not found"
            )

    updated_docs = []

    for doc_id in move_data.document_ids:
        try:
            doc_oid = ObjectId(doc_id)
        except Exception:
            continue

        document = await db.documents.find_one({"_id": doc_oid})
        if not document:
            continue

        # Check access
        agent = await db.agents.find_one({"_id": document["agent_id"]})
        if not agent or str(agent["org_id"]) != current_user["org_id"]:
            continue

        if current_user["role"] != "admin":
            if str(document["agent_id"]) not in current_user.get("agent_access", []):
                continue

        # Move document
        await db.documents.update_one(
            {"_id": doc_oid},
            {"$set": {"folder_id": move_data.folder_id}}
        )

        updated_doc = await db.documents.find_one({"_id": doc_oid})
        updated_docs.append(serialize_document(updated_doc))

    logger.info(f"Moved {len(updated_docs)} documents to folder {move_data.folder_id}")

    return updated_docs


@router.post("/tags", response_model=List[Document])
async def bulk_tag_documents(
    tag_data: DocumentBulkTag,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Apply tags to multiple documents.

    Modes:
    - add: Add tags to existing tags
    - replace: Replace all tags with new tags
    - remove: Remove specified tags

    Args:
        tag_data: Document IDs, tags, and mode
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        List of updated documents
    """
    updated_docs = []
    tags_dicts = [tag.model_dump() for tag in tag_data.tags]

    for doc_id in tag_data.document_ids:
        try:
            doc_oid = ObjectId(doc_id)
        except Exception:
            continue

        document = await db.documents.find_one({"_id": doc_oid})
        if not document:
            continue

        # Check access
        agent = await db.agents.find_one({"_id": document["agent_id"]})
        if not agent or str(agent["org_id"]) != current_user["org_id"]:
            continue

        if current_user["role"] != "admin":
            if str(document["agent_id"]) not in current_user.get("agent_access", []):
                continue

        # Apply tags based on mode
        existing_tags = document.get("tags", [])

        if tag_data.mode == "replace":
            new_tags = tags_dicts
        elif tag_data.mode == "remove":
            tag_names_to_remove = {t["name"] for t in tags_dicts}
            new_tags = [t for t in existing_tags if t["name"] not in tag_names_to_remove]
        else:  # add
            existing_names = {t["name"] for t in existing_tags}
            new_tags = existing_tags + [t for t in tags_dicts if t["name"] not in existing_names]

        await db.documents.update_one(
            {"_id": doc_oid},
            {"$set": {"tags": new_tags}}
        )

        updated_doc = await db.documents.find_one({"_id": doc_oid})
        updated_docs.append(serialize_document(updated_doc))

    logger.info(f"Tagged {len(updated_docs)} documents (mode: {tag_data.mode})")

    return updated_docs


@router.get("/favorites", response_model=List[Document])
async def list_favorites(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List all favorite documents.

    Args:
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        List of favorite documents
    """
    # Get accessible agent IDs
    if current_user["role"] == "admin":
        org_agents = await db.agents.find(
            {"org_id": ObjectId(current_user["org_id"])}
        ).to_list(length=1000)
        agent_ids = [agent["_id"] for agent in org_agents]
    else:
        agent_ids = [ObjectId(aid) for aid in current_user.get("agent_access", [])]

    documents = await db.documents.find({
        "agent_id": {"$in": agent_ids},
        "is_favorite": True
    }).sort("uploaded_at", -1).to_list(length=1000)

    return [serialize_document(doc) for doc in documents]


@router.get("/recent", response_model=List[Document])
async def list_recent(
    limit: int = 10,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List recently uploaded documents.

    Args:
        limit: Maximum number of documents (default: 10)
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        List of recent documents
    """
    # Get accessible agent IDs
    if current_user["role"] == "admin":
        org_agents = await db.agents.find(
            {"org_id": ObjectId(current_user["org_id"])}
        ).to_list(length=1000)
        agent_ids = [agent["_id"] for agent in org_agents]
    else:
        agent_ids = [ObjectId(aid) for aid in current_user.get("agent_access", [])]

    documents = await db.documents.find({
        "agent_id": {"$in": agent_ids}
    }).sort("uploaded_at", -1).limit(min(limit, 50)).to_list(length=limit)

    return [serialize_document(doc) for doc in documents]
