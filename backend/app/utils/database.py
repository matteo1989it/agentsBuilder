"""
Database connection managers for MongoDB, ElasticSearch, and Qdrant.
Provides async connections and lifecycle management.
"""
import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from elasticsearch import AsyncElasticsearch
from qdrant_client import QdrantClient

from app.config import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages all database connections."""

    def __init__(self):
        self._mongo_client: Optional[AsyncIOMotorClient] = None
        self._mongo_db: Optional[AsyncIOMotorDatabase] = None
        self._elasticsearch: Optional[AsyncElasticsearch] = None
        self._qdrant: Optional[QdrantClient] = None

    @property
    def mongodb(self) -> AsyncIOMotorDatabase:
        """Get MongoDB database instance."""
        if self._mongo_db is None:
            raise RuntimeError("MongoDB not connected. Call connect_to_databases() first.")
        return self._mongo_db

    @property
    def elasticsearch(self) -> AsyncElasticsearch:
        """Get ElasticSearch client instance."""
        if self._elasticsearch is None:
            raise RuntimeError("ElasticSearch not connected. Call connect_to_databases() first.")
        return self._elasticsearch

    @property
    def qdrant(self) -> QdrantClient:
        """Get Qdrant client instance."""
        if self._qdrant is None:
            raise RuntimeError("Qdrant not connected. Call connect_to_databases() first.")
        return self._qdrant

    async def connect_mongodb(self):
        """Connect to MongoDB."""
        try:
            logger.info(f"Connecting to MongoDB at {settings.MONGODB_URI}")
            self._mongo_client = AsyncIOMotorClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=5000,
                maxPoolSize=50,
                minPoolSize=10
            )
            self._mongo_db = self._mongo_client[settings.MONGODB_DATABASE]

            # Test connection
            await self._mongo_client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB database: {settings.MONGODB_DATABASE}")

            # Create indexes
            await self._create_mongodb_indexes()

        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise

    async def connect_elasticsearch(self):
        """Connect to ElasticSearch."""
        try:
            logger.info(f"Connecting to ElasticSearch at {settings.ELASTICSEARCH_URL}")
            self._elasticsearch = AsyncElasticsearch(
                [settings.ELASTICSEARCH_URL],
                request_timeout=30,
                max_retries=3,
                retry_on_timeout=True
            )

            # Test connection
            info = await self._elasticsearch.info()
            logger.info(f"Successfully connected to ElasticSearch: {info['version']['number']}")

        except Exception as e:
            logger.error(f"Failed to connect to ElasticSearch: {e}")
            raise

    async def connect_qdrant(self):
        """Connect to Qdrant."""
        try:
            logger.info(f"Connecting to Qdrant at {settings.QDRANT_URL}")
            self._qdrant = QdrantClient(url=settings.QDRANT_URL)

            # Test connection
            collections = self._qdrant.get_collections()
            logger.info(f"Successfully connected to Qdrant. Collections: {len(collections.collections)}")

        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise

    async def _create_mongodb_indexes(self):
        """Create MongoDB indexes for collections."""
        try:
            # Users collection indexes
            await self._mongo_db.users.create_index("logto_user_id", unique=True)
            await self._mongo_db.users.create_index("email")
            await self._mongo_db.users.create_index("org_id")

            # Agents collection indexes
            await self._mongo_db.agents.create_index("org_id")
            await self._mongo_db.agents.create_index([("name", 1), ("org_id", 1)])

            # Conversations collection indexes
            await self._mongo_db.conversations.create_index("user_id")
            await self._mongo_db.conversations.create_index("agent_id")
            await self._mongo_db.conversations.create_index([("user_id", 1), ("agent_id", 1)])
            await self._mongo_db.conversations.create_index("last_message_at")

            # Documents collection indexes
            await self._mongo_db.documents.create_index("agent_id")

            # Organization variables indexes
            await self._mongo_db.organization_variables.create_index("org_id", unique=True)

            # Agent variables indexes
            await self._mongo_db.agent_variables.create_index("agent_id", unique=True)

            # User variables indexes
            await self._mongo_db.user_variables.create_index("user_id", unique=True)

            # Session variables indexes with TTL
            await self._mongo_db.session_variables.create_index("conversation_id")
            await self._mongo_db.session_variables.create_index(
                "expires_at",
                expireAfterSeconds=0  # TTL index - documents expire at expires_at time
            )

            logger.info("MongoDB indexes created successfully")

        except Exception as e:
            logger.warning(f"Failed to create some MongoDB indexes: {e}")

    async def close_mongodb(self):
        """Close MongoDB connection."""
        if self._mongo_client:
            self._mongo_client.close()
            logger.info("MongoDB connection closed")

    async def close_elasticsearch(self):
        """Close ElasticSearch connection."""
        if self._elasticsearch:
            await self._elasticsearch.close()
            logger.info("ElasticSearch connection closed")

    async def close_qdrant(self):
        """Close Qdrant connection."""
        if self._qdrant:
            self._qdrant.close()
            logger.info("Qdrant connection closed")


# Global database manager instance
db_manager = DatabaseManager()


async def connect_to_databases():
    """Connect to all databases."""
    logger.info("Initializing database connections...")
    await db_manager.connect_mongodb()
    await db_manager.connect_elasticsearch()
    await db_manager.connect_qdrant()
    logger.info("All database connections established")


async def close_database_connections():
    """Close all database connections."""
    logger.info("Closing database connections...")
    await db_manager.close_mongodb()
    await db_manager.close_elasticsearch()
    await db_manager.close_qdrant()
    logger.info("All database connections closed")


def get_mongodb() -> AsyncIOMotorDatabase:
    """Dependency to get MongoDB database."""
    return db_manager.mongodb


def get_elasticsearch() -> AsyncElasticsearch:
    """Dependency to get ElasticSearch client."""
    return db_manager.elasticsearch


def get_qdrant() -> QdrantClient:
    """Dependency to get Qdrant client."""
    return db_manager.qdrant
