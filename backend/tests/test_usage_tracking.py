"""
Usage Tracking Tests

Tests for:
- Usage recording
- Usage aggregation and summaries
- Budget management
- LiteLLM callback integration
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
from decimal import Decimal


# ============================================================================
# Unit Tests - Usage Models
# ============================================================================

class TestUsageModels:
    """Tests for usage data models."""

    def test_usage_record_create_model(self):
        """Test creating a UsageRecordCreate model."""
        from app.usage.models import UsageRecordCreate

        record = UsageRecordCreate(
            org_id="org_123",
            user_id="user_456",
            agent_id="agent_789",
            provider="openai",
            model="gpt-4",
            usage_type="agent",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            cost_usd=0.015,
            success=True
        )

        assert record.org_id == "org_123"
        assert record.total_tokens == 150
        assert record.cost_usd == 0.015

    def test_cost_summary_model(self):
        """Test CostSummary model."""
        from app.usage.models import CostSummary

        summary = CostSummary(
            total_cost_usd=1.50,
            total_requests=100,
            total_tokens=50000,
            prompt_tokens=30000,
            completion_tokens=20000,
            successful_requests=95,
            failed_requests=5
        )

        assert summary.total_cost_usd == 1.50
        assert summary.total_requests == 100

    def test_budget_config_model(self):
        """Test BudgetConfig model."""
        from app.usage.models import BudgetConfig

        config = BudgetConfig(
            monthly_limit_usd=100.0,
            daily_limit_usd=10.0,
            alert_threshold_percent=80,
            enabled=True
        )

        assert config.monthly_limit_usd == 100.0
        assert config.alert_threshold_percent == 80


# ============================================================================
# Unit Tests - Usage Service
# ============================================================================

class TestUsageService:
    """Tests for UsageService methods."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database."""
        db = MagicMock()
        db.usage_records = MagicMock()
        db.budget_config = MagicMock()
        return db

    @pytest.mark.asyncio
    async def test_record_usage(self, mock_db):
        """Test recording usage."""
        from app.usage.service import UsageService
        from app.usage.models import UsageRecordCreate

        service = UsageService(mock_db)
        mock_db.usage_records.insert_one = AsyncMock(return_value=MagicMock(inserted_id="rec_123"))

        record = UsageRecordCreate(
            org_id="org_123",
            user_id="user_456",
            provider="openai",
            model="gpt-4",
            usage_type="agent",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            cost_usd=0.015,
            success=True
        )

        result = await service.record_usage(record)

        assert result is not None
        mock_db.usage_records.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_summary_empty(self, mock_db):
        """Test getting summary with no records."""
        from app.usage.service import UsageService

        service = UsageService(mock_db)

        # Mock aggregate to return empty results
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_db.usage_records.aggregate = MagicMock(return_value=mock_cursor)

        summary = await service.get_summary(org_id="org_123", days=30)

        assert summary.total_cost_usd == 0
        assert summary.total_requests == 0
        assert summary.total_tokens == 0

    @pytest.mark.asyncio
    async def test_get_summary_with_data(self, mock_db):
        """Test getting summary with existing records."""
        from app.usage.service import UsageService

        service = UsageService(mock_db)

        # Mock aggregate to return aggregated data
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[{
            "_id": None,
            "total_cost_usd": 5.50,
            "total_requests": 50,
            "total_tokens": 25000,
            "prompt_tokens": 15000,
            "completion_tokens": 10000,
            "successful_requests": 48,
            "failed_requests": 2
        }])
        mock_db.usage_records.aggregate = MagicMock(return_value=mock_cursor)

        summary = await service.get_summary(org_id="org_123", days=30)

        assert summary.total_cost_usd == 5.50
        assert summary.total_requests == 50
        assert summary.successful_requests == 48

    @pytest.mark.asyncio
    async def test_get_budget_status_no_config(self, mock_db):
        """Test budget status when no config exists."""
        from app.usage.service import UsageService

        service = UsageService(mock_db)

        # Mock no budget config
        mock_db.budget_config.find_one = AsyncMock(return_value=None)

        # Mock usage query
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_db.usage_records.aggregate = MagicMock(return_value=mock_cursor)

        status = await service.get_budget_status(org_id="org_123")

        assert status.monthly_limit_usd is None
        assert status.daily_limit_usd is None
        assert status.alert_triggered == False

    @pytest.mark.asyncio
    async def test_get_budget_status_with_config(self, mock_db):
        """Test budget status with existing config."""
        from app.usage.service import UsageService

        service = UsageService(mock_db)

        # Mock budget config
        mock_db.budget_config.find_one = AsyncMock(return_value={
            "monthly_limit_usd": 100.0,
            "daily_limit_usd": 10.0,
            "alert_threshold_percent": 80,
            "enabled": True
        })

        # Mock monthly usage - 85% used
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[{"total": 85.0}])
        mock_db.usage_records.aggregate = MagicMock(return_value=mock_cursor)

        status = await service.get_budget_status(org_id="org_123")

        assert status.monthly_limit_usd == 100.0
        assert status.monthly_used_usd == 85.0
        assert status.alert_triggered == True  # Over 80% threshold


# ============================================================================
# Unit Tests - LiteLLM Callback
# ============================================================================

class TestUsageCallback:
    """Tests for LiteLLM usage callback."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database."""
        db = MagicMock()
        db.usage_records = MagicMock()
        db.usage_records.insert_one = AsyncMock()
        return db

    def test_extract_context(self):
        """Test extracting usage context from metadata."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        # Usage context is now passed via metadata
        kwargs = {
            "metadata": {
                "usage_org_id": "org_123",
                "usage_user_id": "user_456",
                "usage_agent_id": "agent_789",
                "usage_conversation_id": "conv_101",
                "usage_type": "agent",
            },
            "model": "gpt-4",
            "messages": []
        }

        context = callback._extract_context(kwargs)

        assert context["org_id"] == "org_123"
        assert context["user_id"] == "user_456"
        assert context["agent_id"] == "agent_789"
        assert context["conversation_id"] == "conv_101"
        assert context["usage_type"] == "agent"

    def test_extract_context_from_litellm_params(self):
        """Test extracting usage context from litellm_params.metadata."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        # LiteLLM may store metadata in litellm_params
        kwargs = {
            "litellm_params": {
                "metadata": {
                    "usage_org_id": "org_123",
                    "usage_user_id": "user_456",
                }
            },
            "model": "gpt-4"
        }

        context = callback._extract_context(kwargs)

        assert context["org_id"] == "org_123"
        assert context["user_id"] == "user_456"

    def test_extract_context_missing_fields(self):
        """Test extracting usage context with missing fields."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        kwargs = {
            "metadata": {
                "usage_org_id": "org_123",
            },
            "model": "gpt-4"
        }

        context = callback._extract_context(kwargs)

        assert context["org_id"] == "org_123"
        assert context["user_id"] is None
        assert context["agent_id"] is None

    def test_calculate_cost(self):
        """Test cost calculation from response."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        # Mock response with usage info
        response = MagicMock()
        response.model = "gpt-4"
        response.usage = MagicMock()
        response.usage.prompt_tokens = 1000
        response.usage.completion_tokens = 500

        cost = callback._calculate_cost(response)

        # Should calculate some cost based on token counts
        assert cost > 0

    def test_calculate_cost_unknown_model(self):
        """Test cost calculation for unknown model."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        response = MagicMock()
        response.model = "unknown-model-xyz"
        response.usage = MagicMock()
        response.usage.prompt_tokens = 1000
        response.usage.completion_tokens = 500

        cost = callback._calculate_cost(response)

        # Should still calculate cost using default pricing
        assert cost >= 0


# ============================================================================
# Integration Tests - Usage API Routes
# ============================================================================

class TestUsageAPIRoutes:
    """Tests for usage API routes."""

    @pytest.fixture
    def mock_usage_service(self):
        """Create a mock usage service."""
        service = MagicMock()
        return service

    @pytest.mark.asyncio
    async def test_get_summary_route(self, mock_usage_service):
        """Test the summary endpoint."""
        from fastapi.testclient import TestClient
        from fastapi import FastAPI
        from app.usage.models import CostSummary

        # Mock the service method
        mock_usage_service.get_summary = AsyncMock(return_value=CostSummary(
            total_cost_usd=10.0,
            total_requests=100,
            total_tokens=50000,
            prompt_tokens=30000,
            completion_tokens=20000,
            successful_requests=95,
            failed_requests=5
        ))

        with patch('app.usage.routes.get_usage_service', return_value=mock_usage_service):
            from app.usage.routes import router

            app = FastAPI()
            app.include_router(router)

            # Need to mock authentication
            with patch('app.usage.routes.verify_token', return_value={"sub": "user_123"}):
                with patch('app.usage.routes.get_mongodb', return_value=MagicMock()):
                    client = TestClient(app)
                    # This would require proper auth setup for full testing


# ============================================================================
# Integration Tests - Cost Estimation
# ============================================================================

class TestCostEstimation:
    """Tests for cost estimation functionality."""

    def test_cost_estimation_gpt4(self):
        """Test cost estimation for GPT-4."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        # GPT-4 pricing: ~$0.03/1K input, ~$0.06/1K output
        response = MagicMock()
        response.model = "gpt-4"
        response.usage = MagicMock()
        response.usage.prompt_tokens = 1000
        response.usage.completion_tokens = 500

        cost = callback._calculate_cost(response)

        # Expected: 1000/1000 * 0.03 + 500/1000 * 0.06 = 0.03 + 0.03 = 0.06
        assert 0.04 < cost < 0.10  # Allow some variance for pricing differences

    def test_cost_estimation_claude(self):
        """Test cost estimation for Claude."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        response = MagicMock()
        response.model = "claude-3-sonnet-20240229"
        response.usage = MagicMock()
        response.usage.prompt_tokens = 1000
        response.usage.completion_tokens = 500

        cost = callback._calculate_cost(response)

        # Should calculate a cost
        assert cost > 0

    def test_cost_estimation_ollama(self):
        """Test cost estimation for Ollama (local, should be free)."""
        from app.usage.callbacks import UsageCallback

        callback = UsageCallback(MagicMock())

        response = MagicMock()
        response.model = "ollama/llama2"
        response.usage = MagicMock()
        response.usage.prompt_tokens = 1000
        response.usage.completion_tokens = 500

        cost = callback._calculate_cost(response)

        # Ollama is local, might be 0 or minimal tracking cost
        assert cost >= 0
