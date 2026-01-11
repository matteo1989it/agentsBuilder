"""
Embedding generation service using HuggingFace sentence-transformers.

This module handles:
- Loading the embedding model (all-MiniLM-L6-v2)
- Generating embeddings for text chunks
- Batch processing for efficiency
"""
import logging
from typing import List
from sentence_transformers import SentenceTransformer
from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings.

    Uses sentence-transformers/all-MiniLM-L6-v2 model which produces
    384-dimensional embeddings optimized for semantic similarity.
    """

    def __init__(self, model_name: str = None):
        """
        Initialize embedding service.

        Args:
            model_name: Name of the sentence-transformer model to use.
                       Defaults to settings.EMBEDDING_MODEL.
        """
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model = None
        logger.info(f"Embedding service initialized with model: {self.model_name}")

    def _load_model(self):
        """Lazy load the embedding model."""
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            logger.info("Embedding model loaded successfully")

    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            List of floats representing the embedding vector (384 dimensions)
        """
        self._load_model()

        # Generate embedding
        embedding = self._model.encode(text, convert_to_tensor=False)

        # Convert to list
        return embedding.tolist()

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.

        Uses batch processing for efficiency.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process in each batch

        Returns:
            List of embedding vectors
        """
        self._load_model()

        if not texts:
            return []

        logger.info(f"Generating embeddings for {len(texts)} texts")

        # Generate embeddings in batches
        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=len(texts) > 100,
            convert_to_tensor=False
        )

        # Convert to list of lists
        result = [emb.tolist() for emb in embeddings]

        logger.info(f"Generated {len(result)} embeddings")
        return result

    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings produced by this model.

        Returns:
            Embedding dimension (384 for all-MiniLM-L6-v2)
        """
        self._load_model()
        return self._model.get_sentence_embedding_dimension()


# Global embedding service instance
_embedding_service: EmbeddingService = None


def get_embedding_service() -> EmbeddingService:
    """
    Get or create the global embedding service instance.

    Returns:
        EmbeddingService instance
    """
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
