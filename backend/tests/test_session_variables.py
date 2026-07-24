"""
Tests for session variables with TTL (Time To Live).

Tests cover:
- Session variable CRUD operations
- TTL expiration behavior
- Variable resolution with session scope
- Access control for session variables
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from bson import ObjectId

from app.variables.service import VariableService
from app.variables.types import VariableScope, VariableContext


@pytest.fixture
async def sample_collections(get_test_db):
    """
    Create sample test data for session variable tests.

    Returns:
        Dictionary with test IDs and database instance
    """
    db = await get_test_db()

    # Create test organization
    org_result = await db.organizations.insert_one({
        "name": "Test Org",
        "created_at": datetime.utcnow()
    })
    org_id = str(org_result.inserted_id)

    # Create test user
    user_result = await db.users.insert_one({
        "logto_user_id": "test_user_123",
        "email": "test@example.com",
        "name": "Test User",
        "org_id": org_result.inserted_id,
        "role": "user",
        "agent_access": [],
        "created_at": datetime.utcnow()
    })
    user_id = str(user_result.inserted_id)

    # Create test agent
    agent_result = await db.agents.insert_one({
        "name": "Test Agent",
        "org_id": org_result.inserted_id,
        "type": "single",
        "system_prompt_template": "You are a helpful assistant.",
        "model_config": {
            "provider": "openai",
            "model": "gpt-4",
            "temperature": 0.7
        },
        "rag_enabled": False,
        "document_ids": [],
        "created_at": datetime.utcnow(),
        "created_by": user_result.inserted_id
    })
    agent_id = str(agent_result.inserted_id)

    # Create test conversation
    conversation_result = await db.conversations.insert_one({
        "user_id": user_result.inserted_id,
        "agent_id": agent_result.inserted_id,
        "messages": [],
        "status": "active",
        "created_at": datetime.utcnow(),
        "last_message_at": datetime.utcnow()
    })
    conversation_id = str(conversation_result.inserted_id)

    yield {
        "db": db,
        "org_id": org_id,
        "user_id": user_id,
        "agent_id": agent_id,
        "conversation_id": conversation_id
    }

    # Cleanup
    await db.organizations.delete_one({"_id": org_result.inserted_id})
    await db.users.delete_one({"_id": user_result.inserted_id})
    await db.agents.delete_one({"_id": agent_result.inserted_id})
    await db.conversations.delete_one({"_id": conversation_result.inserted_id})
    await db.session_variables.delete_many({"conversation_id": conversation_result.inserted_id})


@pytest.mark.asyncio
class TestSessionVariablesCRUD:
    """Test CRUD operations for session variables."""

    async def test_create_session_variables(self, sample_collections):
        """Test creating session variables."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create session variables
        test_vars = {
            "selected_platform": "instagram",
            "date_range": "last_7_days",
            "metric_preference": "engagement"
        }

        result = await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            test_vars,
            merge=False
        )

        assert result == test_vars

        # Verify stored in MongoDB
        doc = await db.session_variables.find_one({
            "conversation_id": ObjectId(conversation_id)
        })

        assert doc is not None
        assert doc["variables"] == test_vars
        assert "expires_at" in doc
        assert "created_at" in doc
        assert "updated_at" in doc

        # Verify expires_at is ~24 hours in future
        now = datetime.utcnow()
        expires_at = doc["expires_at"]
        time_diff = (expires_at - now).total_seconds() / 3600  # hours
        assert 23.5 < time_diff < 24.5  # Allow some variance

    async def test_get_session_variables(self, sample_collections):
        """Test retrieving session variables."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create session variables
        test_vars = {"temp_key": "temp_value"}
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            test_vars
        )

        # Retrieve session variables
        result = await service.get_variables(
            VariableScope.SESSION,
            conversation_id
        )

        assert result == test_vars

    async def test_update_session_variables_merge(self, sample_collections):
        """Test updating session variables with merge."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create initial variables
        initial_vars = {"key1": "value1", "key2": "value2"}
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            initial_vars
        )

        # Update with merge
        update_vars = {"key2": "updated_value2", "key3": "value3"}
        result = await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            update_vars,
            merge=True
        )

        expected = {
            "key1": "value1",
            "key2": "updated_value2",
            "key3": "value3"
        }
        assert result == expected

    async def test_update_session_variables_replace(self, sample_collections):
        """Test updating session variables with replace."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create initial variables
        initial_vars = {"key1": "value1", "key2": "value2"}
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            initial_vars
        )

        # Update with replace
        update_vars = {"key3": "value3"}
        result = await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            update_vars,
            merge=False
        )

        # Should only have new keys
        assert result == update_vars

        # Verify old keys are gone
        retrieved = await service.get_variables(
            VariableScope.SESSION,
            conversation_id
        )
        assert "key1" not in retrieved
        assert "key2" not in retrieved
        assert "key3" in retrieved

    async def test_delete_session_variables(self, sample_collections):
        """Test deleting session variables."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create session variables
        test_vars = {"temp_key": "temp_value"}
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            test_vars
        )

        # Delete session variables
        await service.delete_session_variables(conversation_id)

        # Verify deleted
        doc = await db.session_variables.find_one({
            "conversation_id": ObjectId(conversation_id)
        })
        assert doc is None

        # Get should return empty dict
        result = await service.get_variables(
            VariableScope.SESSION,
            conversation_id
        )
        assert result == {}

    async def test_update_refreshes_ttl(self, sample_collections):
        """Test that updating session variables refreshes the TTL."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create session variables
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            {"key": "value1"}
        )

        # Get initial expires_at
        doc1 = await db.session_variables.find_one({
            "conversation_id": ObjectId(conversation_id)
        })
        expires_at_1 = doc1["expires_at"]

        # Wait a moment
        await asyncio.sleep(1)

        # Update variables
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            {"key": "value2"}
        )

        # Get new expires_at
        doc2 = await db.session_variables.find_one({
            "conversation_id": ObjectId(conversation_id)
        })
        expires_at_2 = doc2["expires_at"]

        # expires_at should be refreshed (newer)
        assert expires_at_2 > expires_at_1


@pytest.mark.asyncio
class TestSessionVariablesResolution:
    """Test variable resolution with session scope."""

    async def test_session_variables_in_context(self, sample_collections):
        """Test that session variables are included in context."""
        data = sample_collections
        db = data["db"]
        org_id = data["org_id"]
        agent_id = data["agent_id"]
        user_id = data["user_id"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Set session variables
        session_vars = {
            "selected_platform": "instagram",
            "temp_preference": "dark_mode"
        }
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            session_vars
        )

        # Build context
        context = await service.build_context(
            org_id=org_id,
            agent_id=agent_id,
            user_id=user_id,
            conversation_id=conversation_id
        )

        # Verify session variables are in context
        assert context.session == session_vars
        assert "selected_platform" in context.session
        assert context.session["selected_platform"] == "instagram"

    async def test_session_variable_resolution_priority(self, sample_collections):
        """Test that session variables have correct priority."""
        data = sample_collections
        db = data["db"]
        org_id = data["org_id"]
        agent_id = data["agent_id"]
        user_id = data["user_id"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Set user variables
        await service.update_variables(
            VariableScope.USER,
            user_id,
            {"preference": "user_value"}
        )

        # Set session variables (should override user)
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            {"preference": "session_value"}
        )

        # Build context
        context = await service.build_context(
            org_id=org_id,
            agent_id=agent_id,
            user_id=user_id,
            conversation_id=conversation_id
        )

        # Resolve variable (session should win)
        resolved = service.resolve_variable("preference", context)
        assert resolved == "session_value"

    async def test_context_overrides_session(self, sample_collections):
        """Test that context (runtime) variables override session."""
        data = sample_collections
        db = data["db"]
        org_id = data["org_id"]
        agent_id = data["agent_id"]
        user_id = data["user_id"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Set session variables
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            {"dynamic_value": "session_dynamic"}
        )

        # Build context with runtime context
        runtime_context = {"dynamic_value": "context_dynamic"}
        context = await service.build_context(
            org_id=org_id,
            agent_id=agent_id,
            user_id=user_id,
            conversation_id=conversation_id,
            runtime_context=runtime_context
        )

        # Resolve variable (context should win)
        resolved = service.resolve_variable("dynamic_value", context)
        assert resolved == "context_dynamic"


@pytest.mark.asyncio
class TestSessionVariablesTTL:
    """Test TTL (Time To Live) behavior for session variables."""

    async def test_ttl_index_exists(self, sample_collections):
        """Test that TTL index is created on session_variables collection."""
        db = sample_collections["db"]

        # Get indexes
        indexes = await db.session_variables.index_information()

        # Check for expires_at index
        has_ttl_index = False
        for index_name, index_info in indexes.items():
            if index_info.get("expireAfterSeconds") is not None:
                # Found TTL index
                has_ttl_index = True
                assert index_info["expireAfterSeconds"] == 0
                # Verify it's on expires_at field
                assert ("expires_at", 1) in index_info["key"]

        assert has_ttl_index, "TTL index not found on session_variables collection"

    async def test_expired_document_structure(self, sample_collections):
        """Test that expired documents have correct structure for TTL deletion."""
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        service = VariableService(db)

        # Create session variables
        await service.update_variables(
            VariableScope.SESSION,
            conversation_id,
            {"test_key": "test_value"}
        )

        # Get document
        doc = await db.session_variables.find_one({
            "conversation_id": ObjectId(conversation_id)
        })

        # Verify required fields for TTL
        assert "expires_at" in doc
        assert isinstance(doc["expires_at"], datetime)

        # Verify expires_at is in the future
        now = datetime.utcnow()
        assert doc["expires_at"] > now

    async def test_manual_expiration_simulation(self, sample_collections):
        """
        Test manual expiration by setting expires_at in the past.

        Note: MongoDB TTL monitor runs every 60 seconds, so we can't test
        actual automatic deletion. Instead, we verify the structure is correct.
        """
        data = sample_collections
        db = data["db"]
        conversation_id = data["conversation_id"]

        # Insert document with past expires_at
        past_time = datetime.utcnow() - timedelta(hours=25)

        await db.session_variables.insert_one({
            "conversation_id": ObjectId(conversation_id),
            "variables": {"expired": "value"},
            "expires_at": past_time,
            "created_at": past_time,
            "updated_at": past_time
        })

        # Document exists now
        doc = await db.session_variables.find_one({
            "conversation_id": ObjectId(conversation_id)
        })
        assert doc is not None

        # In production, MongoDB would delete this within 60 seconds
        # We can't wait that long in tests, so we just verify structure
        assert doc["expires_at"] < datetime.utcnow()


@pytest.fixture
async def get_test_db():
    """
    Get test database instance.

    This fixture should be overridden in conftest.py with actual DB connection.
    """
    from app.utils.database import get_mongodb
    return get_mongodb


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
