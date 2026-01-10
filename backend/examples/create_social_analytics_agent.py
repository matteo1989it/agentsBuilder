"""
Example: Create Social Analytics Agent with MCP Tools

This script demonstrates how to create an agent configured with the
Social Analytics MCP server for Instagram and Facebook insights.
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from datetime import datetime

# MongoDB connection (adjust as needed)
MONGODB_URI = "mongodb://localhost:27017"
DATABASE_NAME = "ai_agent_platform"


async def create_social_analytics_agent(org_id: str):
    """
    Create a Social Analytics Expert agent with MCP tools.

    Args:
        org_id: Organization ID

    Returns:
        Agent ID
    """
    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[DATABASE_NAME]

    # Agent configuration
    agent = {
        "org_id": ObjectId(org_id),
        "name": "Social Analytics Expert",
        "type": "single",
        "system_prompt_template": """You are a social media analytics expert for {{organization.company_name}}.

Your role is to help users understand and improve their social media performance on Instagram and Facebook.

User Information:
- Name: {{user.name}}
- Role: {{user.role | default:'user'}}
- Instagram Profile: {{user.instagram_profile_id | default:'Not configured'}}

Current Context:
- Date: {{system.current_date}}
- Time: {{system.current_time}}

You have access to tools that can retrieve Instagram and Facebook metrics, insights, and content.
Use these tools to answer user questions about their social media performance.

Guidelines:
1. Always greet users by name
2. Ask clarifying questions if the user's request is ambiguous
3. Use the tools to fetch actual data rather than making assumptions
4. Explain metrics in business terms, not just raw numbers
5. Provide actionable recommendations based on the data
6. If a required profile ID is missing, ask the user to provide it

Be concise, helpful, and data-driven in your responses.""",

        "model_config": {
            "provider": "openai",
            "model": "gpt-4-turbo-preview",
            "temperature": 0.7,
            "max_tokens": 2000
        },

        "tools": [
            {
                "type": "mcp_server",
                "name": "social_analytics",
                "config": {
                    "url": "http://localhost:8001",  # MCP server URL
                    "timeout": 30
                }
            }
        ],

        "rag_enabled": False,
        "document_ids": [],

        "agent_variables": {
            "agent_specialty": "social media analytics",
            "max_insights_per_request": 10,
            "default_date_range": "last_30_days"
        },

        "required_user_variables": ["name"],
        "optional_user_variables": ["instagram_profile_id", "facebook_page_id", "role", "timezone"],

        "created_at": datetime.utcnow(),
        "created_by": ObjectId(org_id)  # Assuming org admin
    }

    # Insert agent
    result = await db.agents.insert_one(agent)
    agent_id = str(result.inserted_id)

    print(f"✅ Created Social Analytics Expert agent")
    print(f"   Agent ID: {agent_id}")
    print(f"   Organization: {org_id}")
    print(f"   Tools: {len(agent['tools'])} MCP server(s)")
    print()

    # Print tool details
    for tool in agent["tools"]:
        print(f"   MCP Server: {tool['name']}")
        print(f"   URL: {tool['config']['url']}")
        print()

    return agent_id


async def example_user_setup(user_id: str, db):
    """
    Example: Set up user variables for social analytics.

    Args:
        user_id: User ID
        db: MongoDB database
    """
    # Set user variables
    user_variables = {
        "user_id": ObjectId(user_id),
        "variables": {
            "name": "John Doe",
            "role": "marketing_manager",
            "timezone": "America/New_York",
            "instagram_profile_id": "123456789",  # Example profile ID
            "facebook_page_id": "987654321"       # Example page ID
        },
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    await db.user_variables.update_one(
        {"user_id": ObjectId(user_id)},
        {"$set": user_variables},
        upsert=True
    )

    print(f"✅ Set up user variables for user {user_id}")
    print(f"   Name: {user_variables['variables']['name']}")
    print(f"   Role: {user_variables['variables']['role']}")
    print(f"   Instagram Profile: {user_variables['variables']['instagram_profile_id']}")


async def main():
    """Main example function."""
    print("=" * 60)
    print("Social Analytics Agent Setup Example")
    print("=" * 60)
    print()

    # Example organization and user IDs (replace with real IDs)
    org_id = "507f1f77bcf86cd799439011"
    user_id = "507f1f77bcf86cd799439022"

    print("NOTE: Replace org_id and user_id with actual IDs from your database")
    print()

    # Create agent
    agent_id = await create_social_analytics_agent(org_id)

    # Set up user variables (optional)
    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    await example_user_setup(user_id, db)

    print()
    print("=" * 60)
    print("Setup Complete!")
    print("=" * 60)
    print()
    print("Next Steps:")
    print()
    print("1. Ensure the Social Analytics MCP server is running:")
    print("   cd mcp-servers/social-analytics")
    print("   python main.py")
    print()
    print("2. Assign the agent to users:")
    print(f"   - Agent ID: {agent_id}")
    print("   - Use the admin API to assign to user's agent_access array")
    print()
    print("3. Test via WebSocket chat:")
    print(f"   ws://localhost:8000/ws/chat/{agent_id}?token=YOUR_JWT")
    print()
    print("4. Example user messages:")
    print("   - 'What is my Instagram engagement rate this month?'")
    print("   - 'Show me my top performing posts'")
    print("   - 'How is my Facebook page doing compared to last week?'")
    print()


if __name__ == "__main__":
    asyncio.run(main())
