# AI Agent Platform

A flexible platform for building and deploying custom AI agents with document access, external APIs/MCP servers, and multi-model provider support.

## Project Overview

**Target MVP:** Social Analytics Expert - A mobile chat app where users can ask about their Instagram insights and social strategy.

### Key Features

- **Multi-tenant Architecture**: Organizations, users, and agents with role-based access
- **Variable System**: 6-scope variable resolution (System → Org → Agent → User → Session → Context)
- **Multi-Agent Workflows**: Orchestrate multiple agents with conditional branching
- **RAG Support**: Document upload and retrieval-augmented generation
- **MCP Servers**: Custom tool servers (Model Context Protocol)
- **Streaming Responses**: Real-time token-by-token responses via WebSocket
- **Multi-Model**: OpenAI, Anthropic, and Ollama support

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- LogTo instance (cloud or self-hosted)

### 1. Clone Repository

```bash
git clone <repository-url>
cd agentsBuilder
```

### 2. Start Database Services

```bash
docker-compose -f docker-compose.dev.yml up -d
```

This starts:
- MongoDB (port 27017)
- ElasticSearch (port 9200)
- Qdrant (port 6333)
- Ollama (port 11434)

### 3. Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run development server
uvicorn app.main:app --reload
```

Backend runs at http://localhost:8000

API documentation: http://localhost:8000/docs

### 4. Setup LogTo

**Option A: Cloud** (Recommended)
1. Sign up at https://cloud.logto.io
2. Create a new application (Next.js)
3. Note your App ID and Endpoint
4. Configure redirect URIs:
   - `http://localhost:3000/api/auth/callback`
   - `http://localhost:3000/api/auth/sign-out-callback`

**Option B: Self-hosted**
```bash
docker run -d \
  --name logto \
  -p 3001:3001 \
  -p 3002:3002 \
  -e DB_URL=postgres://user:pass@host:5432/logto \
  svhd/logto:latest
```

## Project Structure

```
agentsBuilder/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── main.py         # Application entry
│   │   ├── config.py       # Configuration
│   │   ├── api/routes/     # API endpoints
│   │   ├── auth/           # Authentication
│   │   ├── models/         # Data models
│   │   ├── utils/          # Utilities
│   │   ├── agents/         # LangGraph runtime
│   │   ├── variables/      # Variable system
│   │   ├── rag/            # RAG pipeline
│   │   └── mcp/            # MCP client
│   └── tests/
├── frontend/                # Next.js frontend (coming soon)
├── mcp-servers/             # MCP server implementations (coming soon)
├── sdk/                     # Client SDKs (coming soon)
├── docker-compose.dev.yml   # Development databases
└── CLAUDE.md                # Detailed project specification
```

## Development Status

### ✅ Completed (Week 1-2)

- [x] Project structure setup
- [x] Docker environment (MongoDB, ElasticSearch, Qdrant, Ollama)
- [x] Backend configuration with Pydantic Settings
- [x] Database connection managers
- [x] Data models (User, Agent, Conversation, Document)
- [x] LogTo JWT verification
- [x] User sync endpoint
- [x] Agent CRUD endpoints
- [x] Health check endpoints

### 🚧 In Progress (Week 3-4)

- [ ] Variable service (6-scope resolution)
- [ ] Variable interpolation engine
- [ ] LangGraph agent runtime
- [ ] OpenAI integration
- [ ] WebSocket chat endpoint
- [ ] Streaming responses

### 📅 Upcoming

- Week 5-6: Social Analytics MCP server
- Week 7-8: Management UI (Next.js)
- Week 9-14: RAG, multi-agent workflows, session variables
- Week 15-18: SDK, rate limiting, production deployment

See [CLAUDE.md](./CLAUDE.md) for complete roadmap.

## Documentation

- **[CLAUDE.md](./CLAUDE.md)**: Complete project specification and architecture
- **[Backend README](./backend/README.md)**: Backend setup and API documentation
- **[.env.example](./backend/.env.example)**: Environment configuration reference

## Technology Stack

### Backend
- FastAPI (Python 3.11+)
- LangGraph + LangChain
- MongoDB (primary data)
- ElasticSearch (search/logs)
- Qdrant (vector database)
- LogTo (authentication)

### Frontend (Coming Soon)
- Next.js 14+ (App Router)
- TypeScript
- shadcn/ui + Tailwind CSS
- React Flow (workflow builder)
- Monaco Editor (code editing)

### Model Providers
- OpenAI (GPT-4, GPT-4-turbo)
- Anthropic (Claude 3.5 Sonnet, Claude 3 Opus)
- Ollama (local models)

## Testing

### Backend
```bash
cd backend
pytest
```

### Code Quality
```bash
# Formatting
black backend/app/

# Type checking
mypy backend/app/
```

## API Examples

### Sync User (After LogTo Login)

```bash
curl -X POST http://localhost:8000/api/users/sync \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"org_id": "507f1f77bcf86cd799439011"}'
```

### Create Agent

```bash
curl -X POST http://localhost:8000/api/agents \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "org_id": "507f1f77bcf86cd799439011",
    "name": "Social Analytics Expert",
    "type": "single",
    "system_prompt_template": "You are a social media expert...",
    "model_config": {
      "provider": "openai",
      "model": "gpt-4-turbo-preview",
      "temperature": 0.7
    },
    "tools": [],
    "required_user_variables": ["instagram_profile_id"]
  }'
```

### List Agents

```bash
curl http://localhost:8000/api/agents \
  -H "Authorization: Bearer <jwt_token>"
```

## Troubleshooting

### Docker Services Not Starting

```bash
# Check status
docker-compose -f docker-compose.dev.yml ps

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Restart services
docker-compose -f docker-compose.dev.yml restart
```

### MongoDB Connection Failed

Ensure MongoDB is running:
```bash
docker ps | grep mongo
curl http://localhost:27017  # Should see "It looks like you are trying to access MongoDB..."
```

### JWT Verification Failed

1. Check `LOGTO_ENDPOINT` in backend/.env
2. Verify JWKS endpoint: `curl https://your-logto.com/oidc/jwks`
3. Ensure token is fresh (not expired)

## Contributing

1. Follow the implementation priorities in CLAUDE.md
2. Create feature branches from main
3. Write tests for new functionality
4. Update documentation

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [LogTo Documentation](https://docs.logto.io/)
- [MongoDB Motor Documentation](https://motor.readthedocs.io/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)

## License

[Your License Here]

## Contact

- **Project Lead**: [Your contact]
- **Backend**: [Contact]
- **Frontend**: [Contact]

---

**Last Updated**: January 10, 2025
**Version**: 1.0.0 (Week 1-2 Complete)
