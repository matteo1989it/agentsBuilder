# Social Analytics MCP Server

A Model Context Protocol (MCP) server that provides Instagram and Facebook insights by calling the Bang API.

## Overview

This MCP server exposes social media analytics capabilities as tools that AI agents can use. It integrates with the Bang API (https://bang.elikona.it/api) to retrieve metrics, insights, and content from Instagram and Facebook.

## Features

- **Instagram Insights**: Get metrics like reach, impressions, engagement with flexible filtering and aggregation
- **Facebook Insights**: Get page metrics with similar filtering capabilities
- **Profile Management**: List and retrieve social media profiles
- **Feed Content**: Get Instagram and Facebook feed posts
- **Health Checks**: Monitor Bang API connectivity

## Available Tools

### 1. `get_instagram_insights`
Get Instagram metrics with optional filtering.

**Parameters:**
- `metric` (required): Metric name (e.g., 'reach', 'impressions', 'engagement')
- `profile_id` (optional): Filter by profile ID
- `date_range` (optional): Date range (e.g., 'last_7_days', 'last_30_days')
- `group_by` (optional): Grouping (e.g., 'day', 'week', 'month')
- `aggregation` (optional): Aggregation method (e.g., 'sum', 'avg', 'max', 'min')

### 2. `get_facebook_insights`
Get Facebook page metrics with optional filtering.

**Parameters:** Same as Instagram insights

### 3. `list_profiles`
List all cached social media profiles.

**Parameters:** None

### 4. `get_profile`
Get detailed information about a specific profile.

**Parameters:**
- `profile_id` (required): Profile ID
- `include_insights` (optional): Include insights in response

### 5. `get_instagram_feed`
Get Instagram feed posts.

**Parameters:**
- `profile_id` (optional): Filter by profile
- `date_range` (optional): Date range filter
- `limit` (optional): Max posts (1-100, default 50)

### 6. `get_facebook_feed`
Get Facebook feed posts.

**Parameters:** Same as Instagram feed

## Setup

### Prerequisites

- Python 3.11+
- Bang API access and API key

### Installation

1. **Clone and navigate to directory:**
```bash
cd mcp-servers/social-analytics
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your Bang API credentials
```

4. **Run the server:**
```bash
python main.py
```

The server will start on http://localhost:8001

### Docker Setup

**Build image:**
```bash
docker build -t social-analytics-mcp .
```

**Run container:**
```bash
docker run -d \
  --name social-analytics-mcp \
  -p 8001:8001 \
  -e BANG_API_KEY=your-key \
  social-analytics-mcp
```

## API Endpoints

### Discovery

- `GET /health` - Health check
- `GET /tools` - List available tools with metadata

### Tool Execution

All tool endpoints use POST method:

- `POST /tools/get_instagram_insights`
- `POST /tools/get_facebook_insights`
- `POST /tools/list_profiles`
- `POST /tools/get_profile`
- `POST /tools/get_instagram_feed`
- `POST /tools/get_facebook_feed`

## Example Usage

### Direct HTTP Call

```bash
curl -X POST http://localhost:8001/tools/get_instagram_insights \
  -H "Content-Type: application/json" \
  -d '{
    "metric": "reach",
    "date_range": "last_30_days",
    "aggregation": "sum"
  }'
```

### From Agent Configuration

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

Environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `BANG_API_URL` | Bang API base URL | https://bang.elikona.it/api |
| `BANG_API_KEY` | Bang API authentication key | (required) |
| `BANG_API_TIMEOUT` | Request timeout in seconds | 30 |
| `MCP_SERVER_HOST` | Host to bind to | 0.0.0.0 |
| `MCP_SERVER_PORT` | Port to listen on | 8001 |
| `MCP_SERVER_DEBUG` | Enable debug mode | true |
| `ALLOWED_ORIGINS` | CORS allowed origins | localhost:8000,localhost:3000 |

## Architecture

```
┌─────────────────┐
│   AI Agent      │
│   (Backend)     │
└────────┬────────┘
         │ HTTP
         ▼
┌─────────────────┐
│  MCP Server     │
│  (FastAPI)      │
└────────┬────────┘
         │ HTTP + API Key
         ▼
┌─────────────────┐
│   Bang API      │
│ (elikona.it)    │
└─────────────────┘
```

## Development

### Project Structure

```
social-analytics/
├── main.py              # FastAPI MCP server
├── bang_client.py       # Bang API client
├── config.py            # Configuration with Pydantic
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container image
├── .env.example         # Environment template
└── README.md           # This file
```

### Running Tests

```bash
# TODO: Add tests
pytest tests/
```

## Integration with AI Agent Platform

This MCP server is designed to work with the AI Agent Platform. To use it:

1. **Deploy the MCP server** (standalone or in Docker)
2. **Configure agent** to use this MCP server in tools array
3. **Set user profile mappings** in backend to map user roles to Bang API profile IDs
4. **Agent runtime** will discover tools via `/tools` endpoint
5. **Agent calls tools** during conversation as needed

Example agent configuration:

```python
agent = Agent(
    name="Social Analytics Expert",
    tools=[
        {
            "type": "mcp_server",
            "name": "social_analytics",
            "config": {"url": "http://social-analytics-mcp:8001"}
        }
    ],
    system_prompt_template="""
You are a social media analytics expert.
Use the available tools to answer questions about Instagram and Facebook metrics.
"""
)
```

## License

Part of the AI Agent Platform project.

## Support

For issues or questions, contact the platform team.
