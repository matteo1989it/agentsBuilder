"""
Main RAG service that coordinates document processing and retrieval.

This service provides a high-level interface for:
- Processing and indexing documents
- Retrieving relevant context for queries
- Managing document lifecycle
"""
import logging
from typing import List, Optional
from pathlib import Path

from app.rag.chunking import get_document_chunker, DocumentChunk
from app.rag.embeddings import get_embedding_service
from app.rag.retrieval import get_retrieval_service, RetrievalResult

logger = logging.getLogger(__name__)


class RAGService:
    """
    High-level RAG service for document processing and retrieval.

    This service coordinates chunking, embedding, and retrieval operations.
    """

    def __init__(self):
        """Initialize RAG service."""
        self.chunker = get_document_chunker()
        self.embedding_service = get_embedding_service()
        self.retrieval_service = get_retrieval_service()
        logger.info("RAG service initialized")

    async def process_document(
        self,
        file_path: str,
        document_id: str,
        agent_id: str,
        file_type: str
    ):
        """
        Process a document and add it to the vector store.

        This method:
        1. Chunks the document
        2. Generates embeddings
        3. Stores in Qdrant

        Args:
            file_path: Path to the document file
            document_id: ID of the document
            agent_id: ID of the agent this document belongs to
            file_type: Type of file (pdf, docx, txt)

        Raises:
            ValueError: If file type is not supported
            FileNotFoundError: If file doesn't exist
        """
        logger.info(
            f"Processing document {document_id} for agent {agent_id}"
        )

        # Check file exists
        if not Path(file_path).exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Chunk the document
        chunks = self.chunker.chunk_document(
            file_path=file_path,
            document_id=document_id,
            file_type=file_type
        )

        if not chunks:
            logger.warning(f"No chunks created from document {document_id}")
            return

        # Add chunks to vector store
        await self.retrieval_service.add_document_chunks(
            agent_id=agent_id,
            chunks=chunks
        )

        logger.info(
            f"Successfully processed document {document_id} "
            f"({len(chunks)} chunks)"
        )

    async def retrieve_context(
        self,
        query: str,
        agent_id: str,
        document_ids: Optional[List[str]] = None,
        top_k: int = 5,
        score_threshold: float = 0.3
    ) -> List[RetrievalResult]:
        """
        Retrieve relevant context for a query.

        Args:
            query: The query text
            agent_id: ID of the agent
            document_ids: Optional list of specific documents to search
            top_k: Number of results to return
            score_threshold: Minimum similarity score (0-1)

        Returns:
            List of relevant document chunks with scores
        """
        logger.info(f"Retrieving context for agent {agent_id}")

        results = await self.retrieval_service.retrieve(
            agent_id=agent_id,
            query=query,
            top_k=top_k,
            score_threshold=score_threshold,
            document_ids=document_ids
        )

        logger.info(f"Retrieved {len(results)} relevant chunks")
        return results

    def format_context(
        self,
        results: List[RetrievalResult],
        max_length: int = 4000
    ) -> str:
        """
        Format retrieval results into a context string for the agent.

        Args:
            results: List of retrieval results
            max_length: Maximum length of context in characters

        Returns:
            Formatted context string
        """
        if not results:
            return ""

        context_parts = []
        current_length = 0

        for idx, result in enumerate(results, 1):
            # Format chunk with metadata
            chunk_text = (
                f"[Document {idx}] (relevance: {result.score:.2f})\n"
                f"{result.text}\n"
            )

            # Check if adding this would exceed max length
            if current_length + len(chunk_text) > max_length:
                break

            context_parts.append(chunk_text)
            current_length += len(chunk_text)

        # Join all parts
        context = "\n---\n\n".join(context_parts)

        if context:
            context = f"**Relevant Context:**\n\n{context}\n\n---\n\n"

        return context

    async def delete_document(
        self,
        document_id: str,
        agent_id: str
    ):
        """
        Delete a document from the vector store.

        Args:
            document_id: ID of the document to delete
            agent_id: ID of the agent
        """
        logger.info(f"Deleting document {document_id} for agent {agent_id}")

        await self.retrieval_service.delete_document(
            agent_id=agent_id,
            document_id=document_id
        )

        logger.info(f"Document {document_id} deleted")

    async def delete_agent_documents(self, agent_id: str):
        """
        Delete all documents for an agent.

        Args:
            agent_id: ID of the agent
        """
        logger.info(f"Deleting all documents for agent {agent_id}")

        await self.retrieval_service.delete_collection(agent_id=agent_id)

        logger.info(f"All documents deleted for agent {agent_id}")


# Global RAG service instance
_rag_service: RAGService = None


def get_rag_service() -> RAGService:
    """
    Get or create the global RAG service instance.

    Returns:
        RAGService instance
    """
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
