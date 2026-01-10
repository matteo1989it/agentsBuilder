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

### 4. Setup MCP Server (Optional - For Social Analytics)

To enable Instagram/Facebook insights tools:

```bash
cd mcp-servers/social-analytics

# Install dependencies
pip install -r requirements.txt

# Configure Bang API
cp .env.example .env
# Edit .env with your BANG_API_KEY

# Run MCP server
python main.py
```

MCP server runs at http://localhost:8001

See [mcp-servers/social-analytics/README.md](mcp-servers/social-analytics/README.md) for details.

### 5. Test the Chat (Optional but Recommended!)

A minimal test UI is included for testing the WebSocket chat:

```bash
# Quick setup with automated script
cd test-ui
./setup-test-agent.sh
# Follow prompts to create a test agent

# Then open the chat UI
open chat.html  # macOS
# Or just open test-ui/chat.html in your browser
```

The test UI provides:
- 🎨 Beautiful standalone chat interface
- 🔄 Real-time streaming responses
- 🔧 Easy configuration (paste JWT & Agent ID)
- 🐛 Debug friendly with status indicators
- 📝 Runtime context testing

See [test-ui/README.md](test-ui/README.md) for detailed instructions.

### 6. Setup LogTo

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
│   │   ├── agents/         # LangGraph runtime ✨
│   │   ├── variables/      # Variable system ✨
│   │   ├── rag/            # RAG pipeline
│   │   └── mcp/            # MCP client
│   └── tests/
├── test-ui/                 # Test chat interface ✨
│   ├── chat.html           # Standalone chat UI
│   ├── setup-test-agent.sh # Setup helper script
│   └── README.md           # Test UI documentation
├── mcp-servers/             # MCP server implementations ✨
│   └── social-analytics/    # Social media insights MCP server
│       ├── main.py          # FastAPI MCP server
│       ├── bang_client.py   # Bang API integration
│       ├── config.py        # Server configuration
│       └── README.md        # Setup and usage docs
├── frontend/                # Next.js frontend (Week 7-8)
├── sdk/                     # Client SDKs (Week 15-18)
├── docker-compose.dev.yml   # Development databases
└── CLAUDE.md                # Detailed project specification
```

## Development Status

### ✅ Completed (Week 1-2: Core Infrastructure)

- [x] Project structure setup
- [x] Docker environment (MongoDB, ElasticSearch, Qdrant, Ollama)
- [x] Backend configuration with Pydantic Settings
- [x] Database connection managers
- [x] Data models (User, Agent, Conversation, Document)
- [x] LogTo JWT verification
- [x] User sync endpoint
- [x] Agent CRUD endpoints
- [x] Health check endpoints

### ✅ Completed (Week 3-4: Agent Runtime & Variables)

- [x] Variable system (6-scope resolution)
- [x] Variable interpolation engine (Jinja2)
- [x] System variables (dates, IDs, etc.)
- [x] Variable API endpoints
- [x] LangGraph agent runtime
- [x] OpenAI integration with streaming
- [x] Anthropic integration
- [x] Ollama integration
- [x] WebSocket chat endpoint
- [x] Real-time streaming responses
- [x] Conversation persistence
- [x] Test chat UI

### ✅ Completed (Week 5-6: MCP Servers & Tool Integration)

- [x] Social Analytics MCP server (FastAPI)
- [x] Bang API client with full endpoint support
- [x] Instagram insights tools
- [x] Facebook insights tools
- [x] Profile management and feed endpoints
- [x] Generic MCP client in backend (works with ANY MCP server)
- [x] MCP client manager for multiple servers
- [x] Tool discovery and validation
- [x] LangChain tool integration
- [x] Agent runtime with tool execution support
- [x] Example agent creation script
- [x] Comprehensive documentation

### 📅 Upcoming

- Week 7-8: Management UI (Next.js)
- Week 9-14: RAG, multi-agent workflows
- Week 15-18: SDK, rate limiting, production deployment

See [CLAUDE.md](./CLAUDE.md) for complete roadmap.

## Documentation

- **[CLAUDE.md](./CLAUDE.md)**: Complete project specification and architecture
- **[Backend README](./backend/README.md)**: Backend setup and API documentation
- **[Test UI README](./test-ui/README.md)**: Chat UI testing guide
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
**Version**: 1.2.0 (Week 1-6 Complete - Core Infrastructure, Agent Runtime & MCP Integration)
