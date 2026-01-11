"""
Pytest configuration and shared fixtures.
"""
import pytest
import asyncio
import os
from pathlib import Path


@pytest.fixture(scope="session")
def event_loop():
    """
    Create an event loop for async tests.
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """
    Setup test environment variables.
    """
    # Set minimal environment variables for testing
    os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
    os.environ.setdefault("MONGODB_DATABASE", "ai_agent_platform_test")
    os.environ.setdefault("ELASTICSEARCH_URL", "http://localhost:9200")
    os.environ.setdefault("QDRANT_URL", "http://localhost:6333")
    os.environ.setdefault("OPENAI_API_KEY", "test-key")
    os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
    os.environ.setdefault("LOGTO_ENDPOINT", "https://test.logto.io")
    os.environ.setdefault("UPLOAD_DIR", "/tmp/test_uploads")
    os.environ.setdefault("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    # Create test upload directory
    upload_dir = Path(os.environ["UPLOAD_DIR"])
    upload_dir.mkdir(parents=True, exist_ok=True)

    yield

    # Cleanup test upload directory
    if upload_dir.exists():
        for file in upload_dir.iterdir():
            file.unlink()
        upload_dir.rmdir()


@pytest.fixture(autouse=True)
def reset_singletons():
    """
    Reset singleton instances between tests to avoid state leakage.
    """
    # Import and reset service singletons
    import app.rag.embeddings as embeddings_module
    import app.rag.chunking as chunking_module
    import app.rag.retrieval as retrieval_module
    import app.rag.service as service_module

    # Reset module-level singleton variables
    embeddings_module._embedding_service = None
    chunking_module._document_chunker = None
    retrieval_module._retrieval_service = None
    service_module._rag_service = None

    yield

    # Reset again after test
    embeddings_module._embedding_service = None
    chunking_module._document_chunker = None
    retrieval_module._retrieval_service = None
    service_module._rag_service = None


@pytest.fixture
async def get_test_db():
    """
    Get test MongoDB database instance.
    
    Creates a new database connection for each test.
    """
    from motor.motor_asyncio import AsyncIOMotorClient
    from app.config import settings
    
    client = AsyncIOMotorClient(settings.MONGODB_URI)
    db = client[settings.MONGODB_DATABASE]
    
    # Ensure TTL index exists for tests
    await db.session_variables.create_index("expires_at", expireAfterSeconds=0)
    
    yield db
    
    # Cleanup - client will be closed by MongoDB
    client.close()
