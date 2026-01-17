# Social Analytics MCP Server

A Model Context Protocol (MCP) compliant server that provides Instagram and Facebook insights by calling the Bang API.

## Overview

This MCP server exposes social media analytics capabilities as tools that AI agents can use. It follows the [MCP standard](https://modelcontextprotocol.io/) and supports two transport modes:

- **STDIO Mode**: For direct integration with Claude Desktop and other MCP clients
- **HTTP Mode**: For server-to-server communication with the AI Agent Platform backend

## Features

- **MCP Standard Compliant**: Uses FastMCP with `@mcp.tool()` decorators
- **Instagram Insights**: Get metrics like reach, impressions, engagement with flexible filtering
- **Facebook Insights**: Get page metrics with similar filtering capabilities
- **Profile Management**: List and retrieve social media profiles
- **Feed Content**: Get Instagram and Facebook feed posts
- **Dual Transport**: Supports both STDIO (Claude Desktop) and HTTP modes

## Available Tools

### 1. `get_instagram_insights`
Get Instagram metrics with optional filtering, grouping, and aggregation.

**Parameters:**
- `metric` (required): Metric name (e.g., 'reach', 'impressions', 'engagement', 'followers', 'profile_views')
- `profile_id` (optional): Filter by profile ID
- `date_range` (optional): Date range (e.g., 'last_7_days', 'last_30_days', 'last_90_days')
- `group_by` (optional): Grouping (e.g., 'day', 'week', 'month')
- `aggregation` (optional): Aggregation method (e.g., 'sum', 'avg', 'max', 'min')

### 2. `get_instagram_feed`
Get Instagram feed posts with engagement metrics.

**Parameters:**
- `profile_id` (optional): Filter by profile
- `date_range` (optional): Date range filter
- `limit` (optional): Max posts (1-100, default 50)

### 3. `get_facebook_insights`
Get Facebook page metrics with optional filtering.

**Parameters:** Same as `get_instagram_insights`

### 4. `get_facebook_feed`
Get Facebook feed posts.

**Parameters:** Same as `get_instagram_feed`

### 5. `list_profiles`
List all cached social media profiles.

**Parameters:** None

### 6. `get_profile`
Get detailed information about a specific profile.

**Parameters:**
- `profile_id` (required): Profile ID
- `include_insights` (optional): Include insights in response (default: false)

## Setup

### Prerequisites

- Python 3.11+
- Bang API access and API key
- (Optional) uv package manager for MCP STDIO mode

### Installation

1. **Navigate to directory:**
```bash
cd mcp-servers/social-analytics
```

2. **Create virtual environment and install dependencies:**
```bash
# Using pip
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Or using uv (recommended for STDIO mode)
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

3. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your Bang API credentials
```

## Running the Server

### STDIO Mode (for Claude Desktop)

Run directly with Python:
```bash
python main.py
```

Or with uv:
```bash
uv run main.py
```

### HTTP Mode (for AI Agent Platform)

Run the HTTP server:
```bash
python http_server.py
```

Or with uvicorn:
```bash
uvicorn http_server:app --host 0.0.0.0 --port 8001
```

The HTTP server will start on http://localhost:8001

## Claude Desktop Configuration

To use this server with Claude for Desktop, add it to your `claude_desktop_config.json`:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%AppData%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "social-analytics": {
      "command": "uv",
      "args": [
        "--directory",
        "/ABSOLUTE/PATH/TO/mcp-servers/social-analytics",
        "run",
        "main.py"
      ],
      "env": {
        "BANG_API_KEY": "your-api-key"
      }
    }
  }
}
```

Or using Python directly:
```json
{
  "mcpServers": {
    "social-analytics": {
      "command": "python",
      "args": ["/ABSOLUTE/PATH/TO/mcp-servers/social-analytics/main.py"],
      "env": {
        "BANG_API_KEY": "your-api-key",
        "BANG_API_URL": "https://bang.elikona.it/api"
      }
    }
  }
}
```

## Docker Setup

### Build image:
```bash
docker build -t social-analytics-mcp .
```

### Run in HTTP mode (default):
```bash
docker run -d \
  --name social-analytics-mcp \
  -p 8001:8001 \
  -e BANG_API_KEY=your-key \
  social-analytics-mcp
```

### Run in STDIO mode:
```bash
docker run -i \
  -e BANG_API_KEY=your-key \
  -e MCP_TRANSPORT=stdio \
  social-analytics-mcp
```

## HTTP API Endpoints

### Discovery
- `GET /health` - Health check with Bang API connectivity status
- `GET /tools` - List available tools with metadata (MCP-compatible format)

### Tool Execution
All tool endpoints accept POST with JSON body:

- `POST /tools/get_instagram_insights`
- `POST /tools/get_instagram_feed`
- `POST /tools/get_facebook_insights`
- `POST /tools/get_facebook_feed`
- `POST /tools/list_profiles` (also supports GET)
- `POST /tools/get_profile`

## Example Usage

### STDIO Mode (Claude Desktop)

Once configured, Claude can use the tools directly:
```
User: What's my Instagram reach for the last 30 days?
Claude: [Uses get_instagram_insights tool with metric="reach", date_range="last_30_days"]
```

### HTTP Mode (curl)

```bash
curl -X POST http://localhost:8001/tools/get_instagram_insights \
  -H "Content-Type: application/json" \
  -d '{
    "metric": "reach",
    "date_range": "last_30_days",
    "aggregation": "sum"
  }'
```

### From AI Agent Platform

Agent configuration:
```json
{
  "tools": [
    {
      "type": "mcp_server",
      "name": "social_analytics",
      "config": {
        "url": "http://localhost:8001"
      }
    }
  ]
}
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `BANG_API_URL` | Bang API base URL | https://bang.elikona.it/api |
| `BANG_API_KEY` | Bang API authentication key | (required) |
| `BANG_API_TIMEOUT` | Request timeout in seconds | 30 |
| `MCP_SERVER_HOST` | Host for HTTP server | 0.0.0.0 |
| `MCP_SERVER_PORT` | Port for HTTP server | 8001 |
| `MCP_SERVER_DEBUG` | Enable debug mode | true |
| `MCP_TRANSPORT` | Transport mode (stdio/http) | stdio |
| `ALLOWED_ORIGINS` | CORS allowed origins | localhost:8000,localhost:3000 |

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    MCP Clients                           │
├──────────────────────┬──────────────────────────────────┤
│   Claude Desktop     │     AI Agent Platform            │
│   (STDIO)            │     (HTTP)                       │
└──────────┬───────────┴───────────────┬──────────────────┘
           │                           │
           ▼                           ▼
┌──────────────────────────────────────────────────────────┐
│              Social Analytics MCP Server                  │
│                                                          │
│  ┌─────────────────┐     ┌──────────────────────────┐   │
│  │   main.py       │     │   http_server.py         │   │
│  │   (FastMCP)     │     │   (FastAPI wrapper)      │   │
│  │   STDIO mode    │     │   HTTP mode              │   │
│  └────────┬────────┘     └───────────┬──────────────┘   │
│           │                          │                   │
│           └──────────┬───────────────┘                   │
│                      │                                   │
│           ┌──────────▼──────────┐                        │
│           │   bang_client.py    │                        │
│           │   (API Client)      │                        │
│           └──────────┬──────────┘                        │
└──────────────────────┼───────────────────────────────────┘
                       │ HTTP + API Key
                       ▼
              ┌─────────────────┐
              │   Bang API      │
              │ (elikona.it)    │
              └─────────────────┘
```

## Project Structure

```
social-analytics/
├── main.py              # MCP server with FastMCP (STDIO mode)
├── http_server.py       # FastAPI HTTP wrapper for server-to-server
├── bang_client.py       # Bang API client
├── config.py            # Configuration with Pydantic
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container image (supports both modes)
├── .env.example         # Environment template
└── README.md            # This file
```

## Development

### Adding New Tools

1. Add the tool function in `main.py` with `@mcp.tool()` decorator:
```python
@mcp.tool()
async def my_new_tool(param1: str, param2: Optional[int] = None) -> str:
    """Tool description for LLM.

    Args:
        param1: Description of param1
        param2: Optional description of param2
    """
    # Implementation
    return json.dumps({"result": "data"})
```

2. Add corresponding HTTP endpoint in `http_server.py`:
```python
class MyNewToolRequest(BaseModel):
    param1: str
    param2: Optional[int] = None

@app.post("/tools/my_new_tool")
async def my_new_tool(request: MyNewToolRequest):
    # Implementation
    return {"success": True, "data": result}
```

3. Add tool metadata to the `/tools` endpoint in `http_server.py`.

### Running Tests

```bash
pytest tests/
```

## Troubleshooting

### STDIO Mode Issues

1. **Server not showing in Claude Desktop**
   - Check your `claude_desktop_config.json` syntax
   - Ensure path is absolute
   - Restart Claude Desktop completely

2. **Tool calls failing**
   - Check logs in `~/Library/Logs/Claude/mcp-server-social-analytics.log`
   - Verify BANG_API_KEY is set correctly

### HTTP Mode Issues

1. **Connection refused**
   - Ensure server is running: `curl http://localhost:8001/health`
   - Check firewall settings

2. **CORS errors**
   - Add your origin to ALLOWED_ORIGINS environment variable

## License

Part of the AI Agent Platform project.

## Support

For issues or questions, contact the platform team.
