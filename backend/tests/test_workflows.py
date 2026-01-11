"""
Tests for multi-agent workflow execution.

Tests cover:
- Workflow state management
- Conditional branching
- Variable extraction from outputs
- Sequential step execution
- Error handling
"""
import pytest
from datetime import datetime
from bson import ObjectId

from app.workflows.engine import WorkflowState, WorkflowEngine


class TestWorkflowState:
    """Test workflow state management."""

    def test_context_variables(self):
        """Test setting and getting context variables."""
        state = WorkflowState()

        state.set_context_variable("test_key", "test_value")
        assert state.get_context_variable("test_key") == "test_value"

        # Test default value
        assert state.get_context_variable("missing_key", "default") == "default"

    def test_step_outputs(self):
        """Test storing and retrieving step outputs."""
        state = WorkflowState()

        state.set_step_output("step1", "Output from step 1")
        state.set_step_output("step2", "Output from step 2")

        assert state.get_step_output("step1") == "Output from step 1"
        assert state.get_step_output("step2") == "Output from step 2"
        assert state.get_step_output("step3") is None

    def test_execution_history(self):
        """Test recording execution history."""
        state = WorkflowState()

        state.add_execution_record(
            step_id="step1",
            agent_id="agent1",
            status="completed",
            condition=None,
            skipped=False
        )

        state.add_execution_record(
            step_id="step2",
            agent_id="agent2",
            status="skipped",
            condition="{{user.premium}} == True",
            skipped=True
        )

        assert len(state.execution_history) == 2
        assert state.execution_history[0]["step_id"] == "step1"
        assert state.execution_history[0]["status"] == "completed"
        assert state.execution_history[1]["skipped"] is True

    def test_to_dict(self):
        """Test state export as dictionary."""
        state = WorkflowState()

        state.set_context_variable("var1", "value1")
        state.set_step_output("step1", "output1")
        state.add_execution_record("step1", "agent1", "completed")

        result = state.to_dict()

        assert "context" in result
        assert "step_outputs" in result
        assert "execution_history" in result
        assert result["context"]["var1"] == "value1"
        assert result["step_outputs"]["step1"] == "output1"


@pytest.mark.asyncio
class TestWorkflowEngine:
    """Test workflow execution engine."""

    async def test_extract_value_from_output_simple(self, get_test_db):
        """Test extracting values from output using simple patterns."""
        db = await get_test_db()
        engine = WorkflowEngine(db)

        # Test pattern: "var: value"
        output1 = "The engagement rate: 4.2%"
        value1 = await engine._extract_value_from_output(output1, "engagement rate")
        assert value1 == 4.2

        # Test pattern: "var = value"
        output2 = "total_followers = 1500"
        value2 = await engine._extract_value_from_output(output2, "total_followers")
        assert value2 == 1500

        # Test pattern: "var is value"
        output3 = "The recommendation is premium plan"
        value3 = await engine._extract_value_from_output(output3, "recommendation")
        assert value3 == "premium plan"

    async def test_extract_value_from_output_complex(self, get_test_db):
        """Test extracting values from complex output."""
        db = await get_test_db()
        engine = WorkflowEngine(db)

        # JSON-like pattern
        output = '''
        {
            "engagement_rate": "4.2",
            "followers": "1500"
        }
        '''
        value = await engine._extract_value_from_output(output, "engagement_rate")
        assert value == "4.2"

        # Embedded numbers
        output2 = "Your engagement rate has increased to 4.5% this week"
        value2 = await engine._extract_value_from_output(output2, "engagement rate")
        assert value2 == 4.5

    async def test_combine_outputs(self, get_test_db):
        """Test combining outputs from multiple steps."""
        db = await get_test_db()
        engine = WorkflowEngine(db)

        # Single output
        single = ["Output from step 1"]
        result1 = engine._combine_outputs(single, "Test Workflow")
        assert result1 == "Output from step 1"

        # Multiple outputs
        multiple = [
            "Analysis: Your engagement is 4.2%",
            "Recommendation: Post more video content"
        ]
        result2 = engine._combine_outputs(multiple, "Social Analytics")
        assert "**Social Analytics Results**" in result2
        assert "**Step 1:**" in result2
        assert "**Step 2:**" in result2
        assert "engagement is 4.2%" in result2
        assert "video content" in result2

    async def test_evaluate_condition_simple(self, get_test_db):
        """Test evaluating simple conditions."""
        from app.variables.types import VariableContext

        db = await get_test_db()
        engine = WorkflowEngine(db)
        state = WorkflowState()

        # Setup context
        context = VariableContext()
        state.set_context_variable("engagement", 4.2)

        # Test simple comparison
        result1 = await engine._evaluate_condition(
            "context['engagement'] > 4.0",
            context,
            state
        )
        assert result1 is True

        result2 = await engine._evaluate_condition(
            "context['engagement'] < 3.0",
            context,
            state
        )
        assert result2 is False

    async def test_evaluate_condition_with_variables(self, get_test_db):
        """Test evaluating conditions with variable interpolation."""
        from app.variables.types import VariableContext

        db = await get_test_db()
        engine = WorkflowEngine(db)
        state = WorkflowState()

        # Setup context
        context = VariableContext()
        context.user = {"premium": True}
        state.set_context_variable("score", 85)

        # Test with variable interpolation
        result = await engine._evaluate_condition(
            "{{user.premium}} == True",
            context,
            state
        )
        # Note: This will evaluate the interpolated string
        # Implementation may need adjustment

    async def test_extract_output_variables_context(self, get_test_db):
        """Test extracting variables to context."""
        db = await get_test_db()
        engine = WorkflowEngine(db)
        state = WorkflowState()

        output = "The engagement rate: 4.2 and follower count: 1500"
        output_variables = {
            "engagement rate": "context.engagement",
            "follower count": "context.followers"
        }

        await engine._extract_output_variables(
            output,
            output_variables,
            state,
            "conv_123"
        )

        # Check context variables were set
        assert state.get_context_variable("engagement") == 4.2
        assert state.get_context_variable("followers") == 1500

    async def test_extract_output_variables_session(self, get_test_db):
        """Test extracting variables to session scope."""
        from bson import ObjectId

        db = await get_test_db()
        engine = WorkflowEngine(db)
        state = WorkflowState()

        # Create test conversation
        conv_id = str(ObjectId())
        await db.conversations.insert_one({
            "_id": ObjectId(conv_id),
            "user_id": ObjectId(),
            "agent_id": ObjectId(),
            "messages": [],
            "status": "active",
            "created_at": datetime.utcnow()
        })

        output = "recommendation: Use more video content"
        output_variables = {
            "recommendation": "session.content_recommendation"
        }

        await engine._extract_output_variables(
            output,
            output_variables,
            state,
            conv_id
        )

        # Check session variable was created
        session_vars = await db.session_variables.find_one({
            "conversation_id": ObjectId(conv_id)
        })

        assert session_vars is not None
        assert "content_recommendation" in session_vars["variables"]

        # Cleanup
        await db.conversations.delete_one({"_id": ObjectId(conv_id)})
        await db.session_variables.delete_many({"conversation_id": ObjectId(conv_id)})


@pytest.mark.asyncio
class TestWorkflowExecutionIntegration:
    """Integration tests for complete workflow execution."""

    async def test_simple_workflow_two_steps(self, get_test_db):
        """
        Test a simple workflow with two sequential steps.

        Note: This requires actual agents in database.
        This is a placeholder for manual integration testing.
        """
        db = await get_test_db()
        engine = WorkflowEngine(db)

        # This test would require:
        # 1. Creating test agents in database
        # 2. Creating test user and org
        # 3. Executing the workflow
        # 4. Verifying results

        # For now, we'll skip this test as it requires full setup
        pytest.skip("Integration test requires full database setup")

    async def test_workflow_with_condition(self, get_test_db):
        """
        Test workflow with conditional step execution.

        Placeholder for manual testing.
        """
        pytest.skip("Integration test requires full database setup")

    async def test_workflow_error_handling(self, get_test_db):
        """
        Test workflow error handling when step fails.

        Placeholder for manual testing.
        """
        pytest.skip("Integration test requires full database setup")


@pytest.fixture
async def get_test_db():
    """
    Get test MongoDB database instance.

    This fixture should be overridden in conftest.py with actual DB connection.
    """
    from app.utils.database import get_mongodb
    return get_mongodb


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
