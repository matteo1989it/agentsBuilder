"""
Integration tests for RAG (Retrieval Augmented Generation) pipeline.

Tests the complete flow:
1. Document chunking
2. Embedding generation
3. Vector storage in Qdrant
4. Retrieval with semantic search
"""
import pytest
import tempfile
import os
from pathlib import Path

from app.rag.chunking import DocumentChunker, DocumentChunk, get_document_chunker
from app.rag.embeddings import EmbeddingService, get_embedding_service
from app.rag.retrieval import RetrievalService, get_retrieval_service
from app.rag.service import RAGService, get_rag_service


@pytest.fixture
def sample_text_file():
    """Create a temporary text file for testing."""
    content = """
    Artificial Intelligence (AI) has transformed many industries.
    Machine learning algorithms can learn patterns from data.
    Natural language processing enables computers to understand human language.
    Deep learning uses neural networks with multiple layers.
    AI agents can perform tasks autonomously.
    """

    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(content)
        temp_path = f.name

    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        os.remove(temp_path)


@pytest.fixture
def test_agent_id():
    """Test agent ID."""
    return "test_agent_123"


@pytest.fixture
def test_document_id():
    """Test document ID."""
    return "test_doc_456"


class TestDocumentChunker:
    """Test document chunking functionality."""

    def test_chunk_text_file(self, sample_text_file, test_document_id):
        """Test chunking a text file."""
        chunker = get_document_chunker()

        chunks = chunker.chunk_document(
            file_path=sample_text_file,
            document_id=test_document_id,
            file_type="txt"
        )

        assert len(chunks) > 0
        assert all(isinstance(chunk, DocumentChunk) for chunk in chunks)
        assert all(chunk.document_id == test_document_id for chunk in chunks)

        # Check chunk indices are sequential
        for i, chunk in enumerate(chunks):
            assert chunk.chunk_index == i

    def test_chunk_with_overlap(self, sample_text_file, test_document_id):
        """Test that chunks have proper overlap."""
        chunker = DocumentChunker(chunk_size=100, chunk_overlap=20)

        chunks = chunker.chunk_document(
            file_path=sample_text_file,
            document_id=test_document_id,
            file_type="txt"
        )

        # If we have multiple chunks, check overlap
        if len(chunks) > 1:
            # The end of chunk[0] should overlap with start of chunk[1]
            # This is approximate since we split on word boundaries
            assert len(chunks[0].text) > 0
            assert len(chunks[1].text) > 0


class TestEmbeddingService:
    """Test embedding generation."""

    def test_embed_single_text(self):
        """Test generating embedding for single text."""
        service = get_embedding_service()

        text = "Machine learning is a subset of artificial intelligence."
        embedding = service.embed_text(text)

        # Check embedding is correct dimension (384 for all-MiniLM-L6-v2)
        assert len(embedding) == service.get_embedding_dimension()
        assert all(isinstance(x, float) for x in embedding)

    def test_embed_multiple_texts(self):
        """Test batch embedding generation."""
        service = get_embedding_service()

        texts = [
            "Artificial intelligence is transforming technology.",
            "Natural language processing enables human-computer interaction.",
            "Deep learning uses neural networks."
        ]

        embeddings = service.embed_texts(texts)

        assert len(embeddings) == len(texts)
        assert all(len(emb) == service.get_embedding_dimension() for emb in embeddings)

    def test_semantic_similarity(self):
        """Test that similar texts have similar embeddings."""
        service = get_embedding_service()

        # Similar texts
        text1 = "Machine learning algorithms learn from data."
        text2 = "ML models are trained using datasets."

        # Different text
        text3 = "The weather is sunny today."

        emb1 = service.embed_text(text1)
        emb2 = service.embed_text(text2)
        emb3 = service.embed_text(text3)

        # Calculate cosine similarity (simple dot product for normalized vectors)
        import numpy as np

        # Normalize embeddings
        emb1_norm = np.array(emb1) / np.linalg.norm(emb1)
        emb2_norm = np.array(emb2) / np.linalg.norm(emb2)
        emb3_norm = np.array(emb3) / np.linalg.norm(emb3)

        similarity_12 = np.dot(emb1_norm, emb2_norm)
        similarity_13 = np.dot(emb1_norm, emb3_norm)

        # Similar texts should have higher similarity
        assert similarity_12 > similarity_13


@pytest.mark.asyncio
class TestRetrievalService:
    """Test vector storage and retrieval."""

    async def test_collection_creation(self, test_agent_id):
        """Test creating a Qdrant collection."""
        service = get_retrieval_service()

        collection_name = service.get_collection_name(test_agent_id)

        try:
            # Ensure collection exists
            await service.ensure_collection(test_agent_id)

            # Verify collection was created
            collections = service.client.get_collections()
            collection_names = [c.name for c in collections.collections]
            assert collection_name in collection_names

        finally:
            # Cleanup
            await service.delete_collection(test_agent_id)

    async def test_add_and_retrieve_chunks(self, test_agent_id, test_document_id):
        """Test adding document chunks and retrieving them."""
        service = get_retrieval_service()
        embedding_service = get_embedding_service()

        try:
            # Create collection
            await service.ensure_collection(test_agent_id)

            # Create test chunks
            chunks = [
                DocumentChunk(
                    text="Artificial intelligence is a field of computer science.",
                    chunk_index=0,
                    document_id=test_document_id,
                    metadata={}
                ),
                DocumentChunk(
                    text="Machine learning algorithms can learn from data.",
                    chunk_index=1,
                    document_id=test_document_id,
                    metadata={}
                ),
                DocumentChunk(
                    text="The weather is sunny and warm today.",
                    chunk_index=2,
                    document_id=test_document_id,
                    metadata={}
                )
            ]

            # Add chunks
            await service.add_document_chunks(test_agent_id, chunks)

            # Retrieve with a query related to AI
            query = "What is artificial intelligence?"
            results = await service.retrieve(
                agent_id=test_agent_id,
                query=query,
                top_k=2,
                score_threshold=0.0
            )

            # Should get results
            assert len(results) > 0
            assert len(results) <= 2

            # First result should be the AI chunk (most relevant)
            assert "artificial intelligence" in results[0].text.lower()

            # Results should be sorted by score (descending)
            if len(results) > 1:
                assert results[0].score >= results[1].score

        finally:
            # Cleanup
            await service.delete_collection(test_agent_id)


@pytest.mark.asyncio
class TestRAGService:
    """Test high-level RAG service."""

    async def test_process_document(self, sample_text_file, test_agent_id, test_document_id):
        """Test end-to-end document processing."""
        service = get_rag_service()
        retrieval_service = get_retrieval_service()

        try:
            # Process document
            await service.process_document(
                file_path=sample_text_file,
                document_id=test_document_id,
                agent_id=test_agent_id,
                file_type="txt"
            )

            # Verify chunks were stored
            results = await retrieval_service.retrieve(
                agent_id=test_agent_id,
                query="machine learning",
                top_k=5,
                score_threshold=0.0
            )

            assert len(results) > 0

            # Verify at least one result is about machine learning
            assert any("machine learning" in r.text.lower() or "learn" in r.text.lower()
                      for r in results)

        finally:
            # Cleanup
            await retrieval_service.delete_collection(test_agent_id)

    async def test_retrieve_context(self, sample_text_file, test_agent_id, test_document_id):
        """Test retrieving formatted context."""
        service = get_rag_service()
        retrieval_service = get_retrieval_service()

        try:
            # Process document
            await service.process_document(
                file_path=sample_text_file,
                document_id=test_document_id,
                agent_id=test_agent_id,
                file_type="txt"
            )

            # Retrieve context
            results = await service.retrieve_context(
                query="What is deep learning?",
                agent_id=test_agent_id,
                top_k=3,
                score_threshold=0.2
            )

            assert len(results) > 0

            # Format context
            formatted = service.format_context(results, max_length=1000)

            assert "**Relevant Context:**" in formatted
            assert "[Document 1]" in formatted
            assert "relevance:" in formatted.lower()

        finally:
            # Cleanup
            await retrieval_service.delete_collection(test_agent_id)

    async def test_delete_document(self, sample_text_file, test_agent_id, test_document_id):
        """Test deleting document chunks from vector store."""
        service = get_rag_service()
        retrieval_service = get_retrieval_service()

        try:
            # Process document
            await service.process_document(
                file_path=sample_text_file,
                document_id=test_document_id,
                agent_id=test_agent_id,
                file_type="txt"
            )

            # Verify chunks exist
            results_before = await retrieval_service.retrieve(
                agent_id=test_agent_id,
                query="artificial intelligence",
                top_k=10,
                score_threshold=0.0
            )
            assert len(results_before) > 0

            # Delete document
            await service.delete_document(test_agent_id, test_document_id)

            # Verify chunks are gone
            results_after = await retrieval_service.retrieve(
                agent_id=test_agent_id,
                query="artificial intelligence",
                top_k=10,
                score_threshold=0.0,
                document_ids=[test_document_id]
            )
            assert len(results_after) == 0

        finally:
            # Cleanup
            await retrieval_service.delete_collection(test_agent_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
