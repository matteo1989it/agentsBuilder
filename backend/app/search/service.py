"""
ElasticSearch service for conversation indexing and search.

Implements:
- Date-based index sharding (conversations-YYYY-MM)
- Real-time message indexing
- Full-text search with highlighting
- Filtering by agent, user, date range
- Pagination support
"""
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk

logger = logging.getLogger(__name__)


class ConversationSearchService:
    """Service for indexing and searching conversations in ElasticSearch."""

    def __init__(self, es_client: AsyncElasticsearch):
        """
        Initialize conversation search service.

        Args:
            es_client: AsyncElasticsearch client instance
        """
        self.es = es_client
        self.index_prefix = "conversations"

    def get_index_name(self, date: datetime) -> str:
        """
        Get index name for a specific date (date-based sharding).

        Format: conversations-YYYY-MM

        Args:
            date: Date for the index

        Returns:
            Index name (e.g., "conversations-2025-01")
        """
        return f"{self.index_prefix}-{date.strftime('%Y-%m')}"

    async def ensure_index(self, date: datetime):
        """
        Ensure ElasticSearch index exists for the given date.

        Creates index with mappings if it doesn't exist.

        Args:
            date: Date for the index
        """
        index_name = self.get_index_name(date)

        # Check if index exists
        exists = await self.es.indices.exists(index=index_name)
        if exists:
            return

        # Create index with mappings
        mappings = {
            "properties": {
                "conversation_id": {"type": "keyword"},
                "user_id": {"type": "keyword"},
                "agent_id": {"type": "keyword"},
                "message_role": {"type": "keyword"},  # user | assistant | system
                "message_content": {
                    "type": "text",
                    "analyzer": "standard",
                    "fields": {
                        "keyword": {"type": "keyword", "ignore_above": 256}
                    }
                },
                "timestamp": {"type": "date"},
                "indexed_at": {"type": "date"}
            }
        }

        settings = {
            "number_of_shards": 1,
            "number_of_replicas": 1,
            "analysis": {
                "analyzer": {
                    "default": {
                        "type": "standard"
                    }
                }
            }
        }

        try:
            await self.es.indices.create(
                index=index_name,
                mappings=mappings,
                settings=settings
            )
            logger.info(f"Created ElasticSearch index: {index_name}")
        except Exception as e:
            logger.error(f"Failed to create index {index_name}: {e}")
            raise

    async def index_message(
        self,
        conversation_id: str,
        user_id: str,
        agent_id: str,
        role: str,
        content: str,
        timestamp: datetime
    ):
        """
        Index a single conversation message.

        Args:
            conversation_id: Conversation ID
            user_id: User ID
            agent_id: Agent ID
            role: Message role (user | assistant | system)
            content: Message content
            timestamp: Message timestamp
        """
        index_name = self.get_index_name(timestamp)

        # Ensure index exists
        await self.ensure_index(timestamp)

        # Prepare document
        doc = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "agent_id": agent_id,
            "message_role": role,
            "message_content": content,
            "timestamp": timestamp.isoformat(),
            "indexed_at": datetime.utcnow().isoformat()
        }

        try:
            # Generate document ID from conversation_id + timestamp
            doc_id = f"{conversation_id}_{timestamp.isoformat()}"

            await self.es.index(
                index=index_name,
                id=doc_id,
                document=doc
            )

            logger.debug(f"Indexed message for conversation {conversation_id}")
        except Exception as e:
            logger.error(f"Failed to index message: {e}")
            # Don't raise - message indexing should not fail conversation

    async def index_conversation_messages(
        self,
        conversation_id: str,
        user_id: str,
        agent_id: str,
        messages: List[Dict[str, Any]]
    ):
        """
        Bulk index all messages from a conversation.

        Args:
            conversation_id: Conversation ID
            user_id: User ID
            agent_id: Agent ID
            messages: List of messages with role, content, timestamp
        """
        if not messages:
            return

        # Group messages by month for index sharding
        messages_by_month = {}
        for msg in messages:
            timestamp = msg.get("timestamp")
            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))

            index_name = self.get_index_name(timestamp)

            if index_name not in messages_by_month:
                messages_by_month[index_name] = []

            messages_by_month[index_name].append({
                "_index": index_name,
                "_id": f"{conversation_id}_{timestamp.isoformat()}",
                "_source": {
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "agent_id": agent_id,
                    "message_role": msg.get("role"),
                    "message_content": msg.get("content"),
                    "timestamp": timestamp.isoformat(),
                    "indexed_at": datetime.utcnow().isoformat()
                }
            })

        # Ensure indexes exist
        for index_name in messages_by_month.keys():
            timestamp = datetime.strptime(index_name.split('-')[-2] + '-' + index_name.split('-')[-1], '%Y-%m')
            await self.ensure_index(timestamp)

        # Bulk index all messages
        try:
            actions = []
            for msgs in messages_by_month.values():
                actions.extend(msgs)

            success, failed = await async_bulk(self.es, actions, raise_on_error=False)

            logger.info(f"Bulk indexed {success} messages for conversation {conversation_id}")
            if failed:
                logger.warning(f"Failed to index {len(failed)} messages")

        except Exception as e:
            logger.error(f"Bulk indexing failed: {e}")

    async def search(
        self,
        query: str,
        user_id: str,
        agent_id: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        Search conversations with full-text search.

        Args:
            query: Search query string
            user_id: User ID (for access control)
            agent_id: Optional agent ID filter
            from_date: Optional start date filter
            to_date: Optional end date filter
            page: Page number (1-indexed)
            page_size: Results per page

        Returns:
            Dictionary with results, total, and pagination info
        """
        # Build ElasticSearch query
        must_clauses = [
            {"term": {"user_id": user_id}},  # Access control
        ]

        # Add query match
        if query:
            must_clauses.append({
                "match": {
                    "message_content": {
                        "query": query,
                        "fuzziness": "AUTO"
                    }
                }
            })

        # Add agent filter
        if agent_id:
            must_clauses.append({"term": {"agent_id": agent_id}})

        # Add date range filter
        if from_date or to_date:
            range_filter = {}
            if from_date:
                range_filter["gte"] = from_date.isoformat()
            if to_date:
                range_filter["lte"] = to_date.isoformat()
            must_clauses.append({"range": {"timestamp": range_filter}})

        # Build full query
        es_query = {
            "query": {
                "bool": {
                    "must": must_clauses
                }
            },
            "highlight": {
                "fields": {
                    "message_content": {
                        "pre_tags": ["<mark>"],
                        "post_tags": ["</mark>"],
                        "fragment_size": 150,
                        "number_of_fragments": 3
                    }
                }
            },
            "sort": [
                {"timestamp": {"order": "desc"}}
            ],
            "from": (page - 1) * page_size,
            "size": page_size
        }

        try:
            # Determine which indices to search
            # Search across all conversation indices (ES will handle missing indices)
            index_pattern = f"{self.index_prefix}-*"

            response = await self.es.search(
                index=index_pattern,
                body=es_query
            )

            # Parse results
            hits = response["hits"]["hits"]
            total = response["hits"]["total"]["value"]

            results = []
            for hit in hits:
                source = hit["_source"]
                result = {
                    "conversation_id": source["conversation_id"],
                    "agent_id": source["agent_id"],
                    "message_role": source["message_role"],
                    "message_content": source["message_content"],
                    "timestamp": source["timestamp"],
                    "score": hit["_score"]
                }

                # Add highlights if available
                if "highlight" in hit:
                    result["highlights"] = hit["highlight"].get("message_content", [])

                results.append(result)

            return {
                "results": results,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size
            }

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {
                "results": [],
                "total": 0,
                "page": page,
                "page_size": page_size,
                "total_pages": 0,
                "error": str(e)
            }

    async def delete_conversation(self, conversation_id: str):
        """
        Delete all messages for a conversation from ElasticSearch.

        Args:
            conversation_id: Conversation ID
        """
        # Delete by query across all indices
        index_pattern = f"{self.index_prefix}-*"

        delete_query = {
            "query": {
                "term": {"conversation_id": conversation_id}
            }
        }

        try:
            response = await self.es.delete_by_query(
                index=index_pattern,
                body=delete_query
            )

            deleted = response.get("deleted", 0)
            logger.info(f"Deleted {deleted} messages for conversation {conversation_id}")

        except Exception as e:
            logger.error(f"Failed to delete conversation messages: {e}")

    async def delete_user_conversations(self, user_id: str):
        """
        Delete all conversations for a user from ElasticSearch.

        Args:
            user_id: User ID
        """
        index_pattern = f"{self.index_prefix}-*"

        delete_query = {
            "query": {
                "term": {"user_id": user_id}
            }
        }

        try:
            response = await self.es.delete_by_query(
                index=index_pattern,
                body=delete_query
            )

            deleted = response.get("deleted", 0)
            logger.info(f"Deleted {deleted} messages for user {user_id}")

        except Exception as e:
            logger.error(f"Failed to delete user conversations: {e}")


# Global singleton
_search_service: Optional[ConversationSearchService] = None


def get_search_service(es_client: AsyncElasticsearch) -> ConversationSearchService:
    """
    Get or create global ConversationSearchService instance.

    Args:
        es_client: ElasticSearch client

    Returns:
        ConversationSearchService instance
    """
    global _search_service
    if _search_service is None:
        _search_service = ConversationSearchService(es_client)
    return _search_service
