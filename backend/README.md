# AI Agent Platform - Backend

FastAPI backend for the AI Agent Platform with LangGraph agent runtime, multi-database support, and LogTo authentication.

## Quick Start

### 1. Start Database Services

From the project root:

```bash
docker-compose -f docker-compose.dev.yml up -d
```

This starts MongoDB, ElasticSearch, Qdrant, and Ollama.

### 2. Setup Python Environment

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

**Required configurations:**
- `LOGTO_ENDPOINT`: Your LogTo instance URL
- `LOGTO_APP_ID`: LogTo application ID
- `OPENAI_API_KEY`: OpenAI API key
- `ANTHROPIC_API_KEY`: Anthropic API key

### 4. Run Development Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or:

```bash
python -m app.main
```

The API will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs (Swagger UI)
- ReDoc: http://localhost:8000/redoc

## Architecture

### Directory Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI application entry
│   ├── config.py               # Pydantic settings
│   ├── api/
│   │   └── routes/
│   │       ├── users.py        # User management endpoints
│   │       ├── agents.py       # Agent CRUD endpoints
│   │       ├── conversations.py (coming soon)
│   │       ├── documents.py    (coming soon)
│   │       └── chat.py         (coming soon)
│   ├── auth/
│   │   ├── jwt_verification.py # LogTo JWT verification
│   │   └── dependencies.py     # Auth dependencies
│   ├── models/
│   │   ├── user.py
│   │   ├── agent.py
│   │   ├── conversation.py
│   │   └── document.py
│   ├── utils/
│   │   ├── database.py         # Database connection managers
│   │   └── logging.py          # Logging configuration
│   ├── agents/                 (Week 3-4)
│   ├── variables/              (Week 3-4)
│   ├── rag/                    (Week 9-14)
│   └── mcp/                    (Week 5-6)
└── tests/
```

### Database Connections

The application connects to multiple databases:
- **MongoDB**: Primary data store (users, agents, conversations)
- **ElasticSearch**: Search and analytics
- **Qdrant**: Vector database for RAG

Connection managers are in `app/utils/database.py`.

## API Endpoints

### Authentication

All endpoints except `/health` and `/` require authentication via LogTo JWT.

**Authorization header:**
```
Authorization: Bearer <jwt_token>
```

### Users

- `POST /api/users/sync` - Sync user from LogTo
- `GET /api/users/me` - Get current user
- `PUT /api/users/me` - Update current user

### Agents

- `GET /api/agents` - List accessible agents
- `POST /api/agents` - Create agent (admin only)
- `GET /api/agents/{id}` - Get agent details
- `PUT /api/agents/{id}` - Update agent (admin only)
- `DELETE /api/agents/{id}` - Delete agent (admin only)

### Health

- `GET /health` - Basic health check
- `GET /health/detailed` - Detailed health with database status

## Authentication Flow

1. User logs in via LogTo (frontend)
2. Frontend receives JWT token
3. Frontend calls `POST /api/users/sync` with `org_id` to create/update user in backend
4. Subsequent requests include JWT in `Authorization` header
5. Backend verifies JWT signature using LogTo's JWKS endpoint
6. Request proceeds with authenticated user context

## Development

### Run Tests

```bash
pytest
```

### Code Formatting

```bash
black app/
```

### Type Checking

```bash
mypy app/
```

## Environment Variables

See `.env.example` for all available configuration options.

### Critical Settings

- `MONGODB_URI`: MongoDB connection string
- `ELASTICSEARCH_URL`: ElasticSearch endpoint
- `QDRANT_URL`: Qdrant endpoint
- `LOGTO_ENDPOINT`: LogTo authentication server
- `OPENAI_API_KEY`: Required for OpenAI models
- `ANTHROPIC_API_KEY`: Required for Anthropic models

## Troubleshooting

### "MongoDB not connected"

Ensure Docker services are running:
```bash
docker-compose -f docker-compose.dev.yml ps
```

### "Token verification failed"

1. Check `LOGTO_ENDPOINT` is correct in `.env`
2. Verify JWKS is accessible: `curl https://your-logto.com/oidc/jwks`
3. Ensure token hasn't expired

### "User not found"

Call `POST /api/users/sync` after login to create user in backend database.

## Next Steps

- Week 3-4: Variable system and agent runtime
- Week 5-6: MCP server integration
- Week 7-8: Frontend integration
- Week 9-14: RAG pipeline and workflows

## Resources

- [CLAUDE.md](../CLAUDE.md) - Complete project specification
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [LogTo Docs](https://docs.logto.io/)
- [LangGraph Docs](https://langchain-ai.github.io/langgraph/)
