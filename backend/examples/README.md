# Backend Examples

This directory contains example scripts demonstrating how to use the AI Agent Platform backend.

## Available Examples

### 1. `create_social_analytics_agent.py`

Creates a Social Analytics Expert agent configured with MCP tools for Instagram and Facebook insights.

**What it demonstrates:**
- Creating an agent with MCP server tools
- Configuring agent variables
- Setting up system prompt templates with variable interpolation
- Required vs optional user variables

**Usage:**
```bash
# 1. Ensure MongoDB is running
# 2. Update org_id and user_id in the script
# 3. Run the script
python examples/create_social_analytics_agent.py
```

**Prerequisites:**
- MongoDB running on localhost:27017
- Social Analytics MCP server running (see mcp-servers/social-analytics/)
- Valid organization and user IDs

**What the agent does:**
- Helps users understand their Instagram and Facebook metrics
- Calls MCP tools to fetch real-time social media data
- Provides business insights and recommendations
- Uses variable interpolation for personalized responses

## Creating Your Own Agents

### Basic Agent Structure

```python
agent = {
    "org_id": ObjectId(org_id),
    "name": "My Custom Agent",
    "type": "single",  # or "workflow"
    "system_prompt_template": """Your prompt with {{variables}}""",

    "model_config": {
        "provider": "openai",  # or "anthropic", "ollama"
        "model": "gpt-4-turbo-preview",
        "temperature": 0.7
    },

    "tools": [
        {
            "type": "mcp_server",
            "name": "my_tool_server",
            "config": {"url": "http://localhost:8001"}
        }
    ],

    "required_user_variables": ["name"],
    "optional_user_variables": ["timezone"],
    "agent_variables": {"custom_setting": "value"}
}
```

### Agent with Multiple MCP Servers

```python
"tools": [
    {
        "type": "mcp_server",
        "name": "social_analytics",
        "config": {"url": "http://social-analytics:8001"}
    },
    {
        "type": "mcp_server",
        "name": "custom_tools",
        "config": {"url": "http://custom-tools:8002"}
    }
]
```

### Variable Interpolation

The platform supports 6 variable scopes (in resolution order):

1. **Context** - Runtime variables
2. **Session** - Temporary conversation state (24h TTL)
3. **User** - User profile data
4. **Agent** - Agent configuration
5. **Organization** - Org-wide settings
6. **System** - Built-in platform variables

**Example prompt template:**
```
You are {{agent.agent_specialty}} for {{organization.company_name}}.

User: {{user.name}} ({{user.role | default:'user'}})
Today: {{system.current_date}}

{{context.special_instructions | default:''}}
```

### System Variables (Always Available)

- `system.current_date` - Current date (YYYY-MM-DD)
- `system.current_time` - Current time (HH:MM:SS)
- `system.current_datetime` - Full datetime (ISO 8601)
- `system.current_timestamp` - Unix timestamp

## Testing Agents

### Via WebSocket

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/chat/{agent_id}?token={jwt}');

ws.send(JSON.stringify({
    message: "Hello!",
    conversation_id: null,  // null for new conversation
    runtime_context: {      // optional
        special_mode: "debug"
    }
}));
```

### Via Test UI

```bash
# Open test-ui/chat.html in browser
# Enter JWT token and agent ID
# Start chatting
```

## Environment Setup

```bash
# Copy environment template
cp ../.env.example ../.env

# Edit with your credentials
nano ../.env

# Required variables:
# - MONGODB_URI
# - OPENAI_API_KEY (or ANTHROPIC_API_KEY, OLLAMA_BASE_URL)
# - LOGTO_ENDPOINT
```

## Common Patterns

### Agent for Document Q&A

```python
agent = {
    "name": "Document Assistant",
    "rag_enabled": True,
    "document_ids": [doc_id1, doc_id2],
    "system_prompt_template": """
        Answer questions based on the provided documents.
        If you don't find the answer in the documents, say so.
    """,
    "tools": []  # No external tools, just RAG
}
```

### Multi-Agent Workflow

```python
agent = {
    "type": "workflow",
    "workflow": [
        {
            "agent_id": analyzer_agent_id,
            "condition": None,  # Always run
            "tools": ["get_data"],
            "output_variables": {"analysis": "session.analysis_result"}
        },
        {
            "agent_id": recommender_agent_id,
            "condition": "{{session.analysis_result}} is not None",
            "tools": [],
            "output_variables": {"recommendations": "context.final_output"}
        }
    ]
}
```

## Troubleshooting

### Agent not responding
- Check MCP server is running and accessible
- Verify JWT token is valid
- Check agent has required user variables set

### Tool calls failing
- Ensure MCP server URL is correct in agent config
- Check MCP server health: `curl http://localhost:8001/health`
- Review MCP server logs for errors

### Variable interpolation errors
- Use `| default:'fallback'` for optional variables
- Check variable names match exactly (case-sensitive)
- Test prompt with `/api/agents/{id}/preview` endpoint

## Further Reading

- [MCP Client Documentation](../app/mcp/README.md)
- [Variable System](../app/variables/README.md)
- [Agent Runtime](../app/agents/README.md)
- [CLAUDE.md](../../CLAUDE.md) - Full platform specification
