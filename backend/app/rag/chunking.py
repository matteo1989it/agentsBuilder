"""
Document chunking service.

This module handles splitting documents into smaller chunks suitable
for embedding and retrieval.
"""
import logging
from typing import List, Dict, Any
from pathlib import Path
import pypdf
import docx

logger = logging.getLogger(__name__)


class DocumentChunk:
    """Represents a chunk of a document."""

    def __init__(
        self,
        text: str,
        chunk_index: int,
        document_id: str,
        metadata: Dict[str, Any] = None
    ):
        """
        Initialize document chunk.

        Args:
            text: The chunk text content
            chunk_index: Index of this chunk in the document
            document_id: ID of the source document
            metadata: Additional metadata
        """
        self.text = text
        self.chunk_index = chunk_index
        self.document_id = document_id
        self.metadata = metadata or {}


class DocumentChunker:
    """
    Service for chunking documents into smaller pieces.

    Supports PDF, DOCX, and TXT files.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        """
        Initialize document chunker.

        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        logger.info(
            f"Document chunker initialized (size={chunk_size}, overlap={chunk_overlap})"
        )

    def chunk_document(
        self,
        file_path: str,
        document_id: str,
        file_type: str
    ) -> List[DocumentChunk]:
        """
        Chunk a document into smaller pieces.

        Args:
            file_path: Path to the document file
            document_id: ID of the document
            file_type: Type of file (pdf, docx, txt)

        Returns:
            List of document chunks

        Raises:
            ValueError: If file type is not supported
        """
        logger.info(f"Chunking document: {file_path} (type={file_type})")

        # Extract text based on file type
        if file_type.lower() == "pdf":
            text = self._extract_pdf(file_path)
        elif file_type.lower() == "docx":
            text = self._extract_docx(file_path)
        elif file_type.lower() == "txt":
            text = self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

        # Split into chunks
        chunks = self._split_text(text, document_id)

        logger.info(f"Created {len(chunks)} chunks from document {document_id}")
        return chunks

    def _extract_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text
        """
        text_parts = []

        with open(file_path, 'rb') as file:
            pdf_reader = pypdf.PdfReader(file)

            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
                except Exception as e:
                    logger.warning(f"Failed to extract page {page_num}: {e}")

        return "\n\n".join(text_parts)

    def _extract_docx(self, file_path: str) -> str:
        """
        Extract text from DOCX file.

        Args:
            file_path: Path to DOCX file

        Returns:
            Extracted text
        """
        doc = docx.Document(file_path)

        text_parts = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)

        return "\n\n".join(text_parts)

    def _extract_txt(self, file_path: str) -> str:
        """
        Extract text from TXT file.

        Args:
            file_path: Path to TXT file

        Returns:
            Extracted text
        """
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()

    def _split_text(
        self,
        text: str,
        document_id: str
    ) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks.

        Args:
            text: Text to split
            document_id: ID of the source document

        Returns:
            List of document chunks
        """
        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            # Calculate end position
            end = start + self.chunk_size

            # Extract chunk
            chunk_text = text[start:end]

            # Clean up chunk
            chunk_text = chunk_text.strip()

            # Only add non-empty chunks
            if chunk_text:
                chunk = DocumentChunk(
                    text=chunk_text,
                    chunk_index=chunk_index,
                    document_id=document_id,
                    metadata={
                        "start_char": start,
                        "end_char": min(end, len(text)),
                        "length": len(chunk_text)
                    }
                )
                chunks.append(chunk)
                chunk_index += 1

            # Move to next chunk with overlap
            start = end - self.chunk_overlap

            # Prevent infinite loop
            if start <= 0 and chunk_index > 0:
                break

        return chunks


# Global chunker instance
_document_chunker: DocumentChunker = None


def get_document_chunker() -> DocumentChunker:
    """
    Get or create the global document chunker instance.

    Returns:
        DocumentChunker instance
    """
    global _document_chunker
    if _document_chunker is None:
        _document_chunker = DocumentChunker()
    return _document_chunker
