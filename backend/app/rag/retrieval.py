"""
Document retrieval service using Qdrant vector database.

This module handles:
- Storing document embeddings in Qdrant
- Retrieving relevant chunks based on query similarity
- Managing per-agent vector collections
"""
import logging
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue
)
from app.config import settings
from app.rag.embeddings import get_embedding_service
from app.rag.chunking import DocumentChunk

logger = logging.getLogger(__name__)


class RetrievalResult:
    """Represents a retrieved document chunk with score."""

    def __init__(
        self,
        text: str,
        score: float,
        document_id: str,
        chunk_index: int,
        metadata: Dict[str, Any] = None
    ):
        """
        Initialize retrieval result.

        Args:
            text: Retrieved chunk text
            score: Similarity score (0-1)
            document_id: ID of source document
            chunk_index: Index of chunk in document
            metadata: Additional metadata
        """
        self.text = text
        self.score = score
        self.document_id = document_id
        self.chunk_index = chunk_index
        self.metadata = metadata or {}


class RetrievalService:
    """
    Service for storing and retrieving document embeddings.

    Uses Qdrant as the vector database.
    """

    def __init__(self):
        """Initialize retrieval service."""
        self.client = QdrantClient(url=settings.QDRANT_URL)
        self.embedding_service = get_embedding_service()
        logger.info("Retrieval service initialized")

    def get_collection_name(self, agent_id: str) -> str:
        """
        Get collection name for an agent.

        Args:
            agent_id: Agent ID

        Returns:
            Collection name
        """
        return f"agent_{agent_id}"

    async def ensure_collection(self, agent_id: str):
        """
        Ensure collection exists for an agent.

        Creates the collection if it doesn't exist.

        Args:
            agent_id: Agent ID
        """
        collection_name = self.get_collection_name(agent_id)

        # Check if collection exists
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]

        if collection_name not in collection_names:
            # Get embedding dimension
            dimension = self.embedding_service.get_embedding_dimension()

            logger.info(
                f"Creating collection {collection_name} with dimension {dimension}"
            )

            # Create collection
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=dimension,
                    distance=Distance.COSINE
                )
            )

            logger.info(f"Collection {collection_name} created successfully")

    async def add_document_chunks(
        self,
        agent_id: str,
        chunks: List[DocumentChunk]
    ):
        """
        Add document chunks to the vector store.

        Args:
            agent_id: Agent ID
            chunks: List of document chunks to add
        """
        if not chunks:
            logger.warning("No chunks to add")
            return

        # Ensure collection exists
        await self.ensure_collection(agent_id)

        collection_name = self.get_collection_name(agent_id)

        logger.info(
            f"Adding {len(chunks)} chunks to collection {collection_name}"
        )

        # Generate embeddings for all chunks
        texts = [chunk.text for chunk in chunks]
        embeddings = self.embedding_service.embed_texts(texts)

        # Create points
        points = []
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point = PointStruct(
                id=idx,  # This will be auto-generated, but we need unique IDs
                vector=embedding,
                payload={
                    "text": chunk.text,
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "metadata": chunk.metadata
                }
            )
            points.append(point)

        # Upload points to Qdrant
        self.client.upsert(
            collection_name=collection_name,
            points=points
        )

        logger.info(f"Successfully added {len(points)} chunks to {collection_name}")

    async def retrieve(
        self,
        agent_id: str,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.0,
        document_ids: Optional[List[str]] = None
    ) -> List[RetrievalResult]:
        """
        Retrieve relevant chunks for a query.

        Args:
            agent_id: Agent ID
            query: Query text
            top_k: Number of results to return
            score_threshold: Minimum similarity score (0-1)
            document_ids: Optional list of document IDs to filter by

        Returns:
            List of retrieval results ordered by relevance
        """
        collection_name = self.get_collection_name(agent_id)

        # Check if collection exists
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]

        if collection_name not in collection_names:
            logger.warning(f"Collection {collection_name} does not exist")
            return []

        logger.info(
            f"Retrieving top {top_k} chunks for query from {collection_name}"
        )

        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)

        # Build filter if document_ids specified
        query_filter = None
        if document_ids:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=doc_id)
                    )
                    for doc_id in document_ids
                ]
            )

        # Search
        search_results = self.client.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=top_k,
            score_threshold=score_threshold,
            query_filter=query_filter
        )

        # Convert to retrieval results
        results = []
        for hit in search_results:
            result = RetrievalResult(
                text=hit.payload["text"],
                score=hit.score,
                document_id=hit.payload["document_id"],
                chunk_index=hit.payload["chunk_index"],
                metadata=hit.payload.get("metadata", {})
            )
            results.append(result)

        logger.info(f"Retrieved {len(results)} chunks")
        return results

    async def delete_document(
        self,
        agent_id: str,
        document_id: str
    ):
        """
        Delete all chunks for a document.

        Args:
            agent_id: Agent ID
            document_id: Document ID to delete
        """
        collection_name = self.get_collection_name(agent_id)

        logger.info(f"Deleting document {document_id} from {collection_name}")

        # Delete points with matching document_id
        self.client.delete(
            collection_name=collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id)
                    )
                ]
            )
        )

        logger.info(f"Deleted document {document_id} from {collection_name}")

    async def delete_collection(self, agent_id: str):
        """
        Delete entire collection for an agent.

        Args:
            agent_id: Agent ID
        """
        collection_name = self.get_collection_name(agent_id)

        logger.info(f"Deleting collection {collection_name}")

        self.client.delete_collection(collection_name=collection_name)

        logger.info(f"Collection {collection_name} deleted")


# Global retrieval service instance
_retrieval_service: RetrievalService = None


def get_retrieval_service() -> RetrievalService:
    """
    Get or create the global retrieval service instance.

    Returns:
        RetrievalService instance
    """
    global _retrieval_service
    if _retrieval_service is None:
        _retrieval_service = RetrievalService()
    return _retrieval_service
