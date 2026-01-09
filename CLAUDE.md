# CLAUDE.md - AI Agent Platform Development Guide

## Project Overview

**Platform Name:** AI Agent Platform
**Goal:** Create a flexible platform for building and deploying custom AI agents with document access, external APIs/MCP servers, and multi-model provider support.

**Target MVP:** Social Analytics Expert - A mobile chat app where users can ask about their Instagram insights and social strategy.

### Key Metrics
- **Initial Target:** 10-20 different agents in Year 1
- **MVP Users:** 20 users/day
- **Architecture:** Multi-tenant, multi-organization
- **Deployment:** Hetzner infrastructure

---

## Technology Stack

### Backend
- **Framework:** FastAPI (Python 3.11+)
- **Agent Runtime:** LangGraph + LangChain
- **Databases:**
  - MongoDB (primary data store)
  - ElasticSearch (search, logs, analytics)
  - Qdrant (vector database for RAG)
  - MySQL (if needed for specific integrations)
- **Authentication:** LogTo (frontend-integrated)
- **Async Runtime:** asyncio + motor (async MongoDB)

### Frontend
- **Management UI:** Next.js 14+ (App Router) with TypeScript
- **UI Library:** shadcn/ui + Tailwind CSS
- **Workflow Builder:** React Flow
- **Code Editor:** Monaco Editor
- **State Management:** React Context + TanStack Query

### Model Providers (MVP)
- OpenAI (GPT-4, GPT-4-turbo)
- Anthropic (Claude 3.5 Sonnet, Claude 3 Opus)
- Ollama (local models)

### Infrastructure
- **Hosting:** Hetzner Cloud
- **Containerization:** Docker + Docker Compose
- **Reverse Proxy:** Traefik
- **Monitoring:** Prometheus + Grafana (planned)

### Client SDK
- **Web:** TypeScript SDK
- **Mobile:** React Native (future), Flutter (future)

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Client Applications                      │
│         (Management UI / Mobile Apps / Web Apps)             │
│                      LogTo Integration                       │
└───────────────────────┬──────────────────────────────────────┘
                        │ JWT Token
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI Orchestration Layer                     │
│  - JWT Verification    - WebSocket Manager                   │
│  - User Sync           - Rate Limiting                       │
│  - Permission Checks   - Session Management                  │
└──────┬──────────────────────┬──────────────────────────────┘
       │                      │
       ▼                      ▼
┌─────────────────┐   ┌──────────────────────────────────┐
│   Data Layer    │   │    Agent Runtime (LangGraph)     │
│                 │   │                                  │
│ MongoDB         │   │ - Multi-agent workflows          │
│ ElasticSearch   │◄──┤ - Model routing                  │
│ Qdrant          │   │ - Tool execution                 │
│                 │   │ - RAG pipeline                   │
└─────────────────┘   └────────┬─────────────────────────┘
                               │
                    ┌──────────┼──────────┐
                    ▼          ▼          ▼
              ┌─────────┐ ┌────────┐ ┌────────┐
              │ OpenAI  │ │Anthropic│ │ Ollama │
              └─────────┘ └────────┘ └────────┘
                               │
                               ▼
                    ┌──────────────────┐
                    │   MCP Servers    │
                    │                  │
                    │ - Social Analytics│
                    │ - Custom Tools   │
                    └──────────────────┘
```

---

## Core Features

### 1. Variable System (6 Scopes)

Variables allow dynamic, personalized agent behavior.

**Variable Scopes (in resolution order):**
1. **System** - Built-in platform variables (dates, IDs, etc.)
2. **Organization** - Org-wide settings (branding, business hours)
3. **Agent** - Agent-specific defaults (specialty, response style)
4. **User** - User profile data (name, preferences, social profiles)
5. **Session** - Temporary conversation state (TTL: 24h)
6. **Context** - Runtime dynamic variables

**Variable Interpolation:**
```
System Prompt Template:
"You are {{agent.agent_specialty}} for {{organization.company_name}}.
User: {{user.name}} ({{user.industry | default:'general'}})
Today: {{system.current_date}}"

Resolves to:
"You are social media analytics for Acme Corp.
User: John Doe (e-commerce)
Today: 2025-01-09"
```

### 2. Multi-Agent Workflows

Agents can collaborate in workflows with conditional branching.

**Example Workflow:**
```python
{
    "steps": [
        {
            "id": "analyze",
            "agent_id": "analytics_agent",
            "condition": None,  # Always run
            "output_variables": {"engagement": "context.engagement_rate"}
        },
        {
            "id": "recommend",
            "agent_id": "strategist_agent",
            "condition": "{{context.engagement_rate}} < 5",  # Only if low
            "output_variables": {"recommendations": "session.recommendations"}
        }
    ]
}
```

### 3. RAG (Retrieval Augmented Generation)

Documents uploaded per-agent are embedded and retrieved for context.

**Pipeline:**
1. Document upload → Split into chunks
2. Generate embeddings (HuggingFace)
3. Store in Qdrant with agent_id filter
4. Query time: Retrieve top-k relevant chunks
5. Inject into context for LLM

### 4. MCP (Model Context Protocol) Servers

Custom tool servers that agents can call.

**Social Analytics MCP Example:**
```python
@mcp_server.tool()
async def get_instagram_insights(
    user_role: str,
    metric: str,
    time_period: str
) -> dict:
    """Fetch Instagram insights for user based on their role."""
    profile_id = await get_profile_from_role(user_role)
    # Call existing FastAPI service
    return await fetch_insights(profile_id, metric, time_period)
```

### 5. Streaming Responses

Real-time token-by-token responses via WebSocket.

**Benefits:**
- Better UX (immediate feedback)
- Progress indication
- Lower perceived latency

### 6. Multi-Tenancy

**Hierarchy:**
- **Organizations** contain multiple users and agents
- **Users** belong to one org, have roles (admin/user)
- **Agents** belong to one org, accessible by assigned users
- **Conversations** belong to one user and one agent

---

## Database Schemas

### MongoDB Collections

#### 1. `organizations`
```javascript
{
    _id: ObjectId,
    name: String,
    created_at: Date,
    settings: {
        timezone: String,
        default_language: String
    }
}
```

#### 2. `users`
```javascript
{
    _id: ObjectId,
    logto_user_id: String,  // From LogTo
    email: String,
    name: String,
    picture: String,
    org_id: ObjectId,
    role: String,  // "admin" | "user"
    agent_access: [ObjectId],  // Agent IDs user can access
    profile_mappings: {
        instagram_profile_id: String,
        facebook_page_id: String,
        // Role-based social profile mappings
    },
    created_at: Date,
    last_login: Date
}
```

#### 3. `agents`
```javascript
{
    _id: ObjectId,
    org_id: ObjectId,
    name: String,
    type: String,  // "single" | "workflow"
    system_prompt_template: String,
    model_config: {
        provider: String,  // "openai" | "anthropic" | "ollama"
        model: String,
        temperature: Number,
        max_tokens: Number
    },
    tools: [
        {
            type: String,  // "mcp_server" | "function" | "api"
            name: String,
            config: Object
        }
    ],
    workflow: [
        {
            agent_id: ObjectId,
            condition: String,  // Python expression
            tools: [String],
            output_variables: Object
        }
    ],
    rag_enabled: Boolean,
    document_ids: [ObjectId],
    agent_variables: Object,  // Agent-specific variables
    required_user_variables: [String],
    optional_user_variables: [String],
    created_at: Date,
    created_by: ObjectId
}
```

#### 4. `conversations`
```javascript
{
    _id: ObjectId,
    user_id: ObjectId,
    agent_id: ObjectId,
    messages: [
        {
            role: String,  // "user" | "assistant"
            content: String,
            timestamp: Date
        }
    ],
    status: String,  // "active" | "archived"
    created_at: Date,
    last_message_at: Date
}
```

#### 5. `documents`
```javascript
{
    _id: ObjectId,
    agent_id: ObjectId,
    filename: String,
    file_type: String,  // "pdf" | "docx" | "txt"
    storage_path: String,
    size_bytes: Number,
    uploaded_at: Date,
    metadata: Object
}
```

#### 6. `organization_variables`
```javascript
{
    _id: ObjectId,
    org_id: ObjectId,
    variables: {
        company_name: String,
        company_website: String,
        brand_voice: String,
        // Custom org variables
    },
    created_at: Date,
    updated_at: Date
}
```

#### 7. `agent_variables`
```javascript
{
    _id: ObjectId,
    agent_id: ObjectId,
    variables: {
        agent_specialty: String,
        max_insights_per_request: Number,
        // Custom agent variables
    },
    created_at: Date,
    updated_at: Date
}
```

#### 8. `user_variables`
```javascript
{
    _id: ObjectId,
    user_id: ObjectId,
    variables: {
        name: String,
        timezone: String,
        communication_style: String,
        preferred_metrics: [String],
        // Custom user variables
    },
    created_at: Date,
    updated_at: Date
}
```

#### 9. `session_variables` (with TTL index)
```javascript
{
    _id: ObjectId,
    conversation_id: ObjectId,
    variables: {
        selected_platform: String,
        current_date_range: String,
        temp_data: Object
    },
    created_at: Date,
    expires_at: Date  // TTL index
}
```

### Qdrant Collections

#### Per-Agent Document Embeddings
```
Collection Name: agent_{agent_id}

Vector Config:
- Size: 384 (for all-MiniLM-L6-v2)
- Distance: Cosine

Payload:
{
    chunk_text: String,
    document_id: String,
    chunk_index: Number,
    metadata: Object
}
```

### ElasticSearch Indices

#### `conversations-*` (date-based)
```json
{
    "conversation_id": "string",
    "user_id": "string",
    "agent_id": "string",
    "message": "string",
    "role": "string",
    "timestamp": "date"
}
```

#### `audit-logs-*`
```json
{
    "user_id": "string",
    "action": "string",
    "resource": "string",
    "timestamp": "date",
    "details": "object"
}
```

---

## Project Structure

```
ai-agent-platform/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app entry
│   │   ├── config.py               # Configuration
│   │   ├── dependencies.py         # Shared dependencies
│   │   │
│   │   ├── auth/
│   │   │   ├── __init__.py
│   │   │   ├── jwt_verification.py # LogTo JWT verification
│   │   │   └── dependencies.py     # Auth dependencies
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── users.py        # User management
│   │   │   │   ├── agents.py       # Agent CRUD
│   │   │   │   ├── conversations.py
│   │   │   │   ├── documents.py
│   │   │   │   ├── variables.py
│   │   │   │   ├── chat.py         # WebSocket chat
│   │   │   │   └── admin.py        # Admin endpoints
│   │   │
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── runtime.py          # LangGraph agent execution
│   │   │   ├── models.py           # Agent config models
│   │   │   └── workflows.py        # Multi-agent workflows
│   │   │
│   │   ├── variables/
│   │   │   ├── __init__.py
│   │   │   ├── types.py            # Variable type definitions
│   │   │   ├── service.py          # Variable management service
│   │   │   └── system_variables.py # Built-in system variables
│   │   │
│   │   ├── rag/
│   │   │   ├── __init__.py
│   │   │   ├── service.py          # RAG pipeline
│   │   │   ├── embeddings.py       # Embedding generation
│   │   │   └── retrieval.py        # Document retrieval
│   │   │
│   │   ├── mcp/
│   │   │   ├── __init__.py
│   │   │   └── client.py           # MCP client integration
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── agent.py
│   │   │   ├── conversation.py
│   │   │   └── document.py
│   │   │
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── database.py         # DB connection managers
│   │       ├── storage.py          # File storage
│   │       └── logging.py
│   │
│   ├── tests/
│   │   ├── test_agents.py
│   │   ├── test_variables.py
│   │   └── test_api.py
│   │
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pyproject.toml
│
├── mcp-servers/
│   ├── social-analytics/
│   │   ├── main.py                 # MCP server for social analytics
│   │   ├── tools/
│   │   │   ├── instagram.py
│   │   │   └── facebook.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   │
│   └── custom-tools/               # Future MCP servers
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── (auth)/
│   │   │   │   └── login/page.tsx
│   │   │   └── (dashboard)/
│   │   │       ├── layout.tsx
│   │   │       ├── agents/
│   │   │       │   ├── page.tsx
│   │   │       │   ├── [id]/page.tsx
│   │   │       │   └── new/page.tsx
│   │   │       ├── workflows/
│   │   │       │   └── builder/page.tsx
│   │   │       ├── documents/
│   │   │       │   └── page.tsx
│   │   │       ├── variables/
│   │   │       │   └── page.tsx
│   │   │       └── monitoring/
│   │   │           └── page.tsx
│   │   │
│   │   ├── components/
│   │   │   ├── ui/                 # shadcn/ui components
│   │   │   ├── agent/
│   │   │   │   ├── AgentConfigForm.tsx
│   │   │   │   ├── PromptEditor.tsx
│   │   │   │   └── ModelSelector.tsx
│   │   │   ├── workflow/
│   │   │   │   ├── WorkflowBuilder.tsx
│   │   │   │   └── WorkflowNode.tsx
│   │   │   ├── variables/
│   │   │   │   ├── VariableEditor.tsx
│   │   │   │   └── VariablePreview.tsx
│   │   │   └── chat/
│   │   │       └── ChatInterface.tsx
│   │   │
│   │   ├── lib/
│   │   │   ├── api.ts              # API client
│   │   │   ├── websocket.ts        # WebSocket manager
│   │   │   ├── auth/
│   │   │   │   ├── logto-config.ts
│   │   │   │   └── auth-context.tsx
│   │   │   └── utils.ts
│   │   │
│   │   └── types/
│   │       ├── agent.ts
│   │       ├── user.ts
│   │       └── variable.ts
│   │
│   ├── public/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── next.config.js
│
├── sdk/
│   ├── typescript/
│   │   ├── src/
│   │   │   ├── index.ts
│   │   │   ├── client.ts           # AgentClient class
│   │   │   ├── websocket.ts
│   │   │   └── types.ts
│   │   ├── package.json
│   │   └── tsconfig.json
│   │
│   └── react-native/               # Future
│
├── docker-compose.yml
├── docker-compose.dev.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## Environment Variables

### Backend `.env`

```bash
# Application
ENVIRONMENT=development
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=true

# LogTo Authentication
LOGTO_ENDPOINT=https://your-logto-instance.com
LOGTO_APP_ID=your-app-id
# JWKS endpoint is automatically derived: {LOGTO_ENDPOINT}/oidc/jwks

# MongoDB
MONGODB_URI=mongodb://mongodb:27017
MONGODB_DATABASE=ai_agent_platform

# ElasticSearch
ELASTICSEARCH_URL=http://elasticsearch:9200

# Qdrant
QDRANT_URL=http://qdrant:6333

# MySQL (if needed)
MYSQL_HOST=mysql
MYSQL_PORT=3306
MYSQL_DATABASE=ai_agents
MYSQL_USER=root
MYSQL_PASSWORD=password

# Model Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OLLAMA_BASE_URL=http://ollama:11434

# Existing Social Analytics API
SOCIAL_ANALYTICS_API_URL=http://existing-api:8000
SOCIAL_ANALYTICS_API_KEY=your-api-key

# Storage
UPLOAD_DIR=/app/uploads
MAX_UPLOAD_SIZE_MB=50

# Security
JWT_SECRET=your-secret-key-change-in-production
ALLOWED_ORIGINS=http://localhost:3000,https://your-domain.com

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60
WEBSOCKET_MAX_CONNECTIONS=100

# Session
SESSION_TTL_HOURS=24

# Embedding Model
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

### Frontend `.env.local`

```bash
# API
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# LogTo
NEXT_PUBLIC_LOGTO_ENDPOINT=https://your-logto-instance.com
NEXT_PUBLIC_LOGTO_APP_ID=your-app-id
LOGTO_APP_SECRET=your-app-secret
LOGTO_COOKIE_SECRET=complex-random-string

# Optional
NEXT_PUBLIC_ENVIRONMENT=development
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- LogTo instance (cloud or self-hosted)

### Initial Setup

#### 1. Clone and Setup Backend

```bash
# Create project structure
mkdir ai-agent-platform && cd ai-agent-platform
mkdir -p backend/app mcp-servers frontend sdk

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Create requirements.txt
cat > requirements.txt << EOF
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6
motor==3.3.2
pymongo==4.6.1
elasticsearch==8.11.1
qdrant-client==1.7.0
python-jose[cryptography]==3.3.0
httpx==0.26.0
pydantic==2.5.3
pydantic-settings==2.1.0
langchain==0.1.0
langchain-openai==0.0.5
langchain-anthropic==0.1.1
langchain-community==0.0.13
langgraph==0.0.20
sentence-transformers==2.3.1
pypdf==3.17.4
python-docx==1.1.0
openpyxl==3.1.2
mcp==0.1.0
websockets==12.0
python-dotenv==1.0.0
EOF

pip install -r requirements.txt
```

#### 2. Setup Docker Services

```bash
# In project root
cat > docker-compose.dev.yml << 'EOF'
version: '3.8'

services:
  mongodb:
    image: mongo:7
    ports:
      - "27017:27017"
    volumes:
      - mongo_data:/data/db
    environment:
      MONGO_INITDB_DATABASE: ai_agent_platform

  elasticsearch:
    image: elasticsearch:8.11.0
    ports:
      - "9200:9200"
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    volumes:
      - es_data:/usr/share/elasticsearch/data

  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage

  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama

volumes:
  mongo_data:
  es_data:
  qdrant_data:
  ollama_data:
EOF

# Start services
docker-compose -f docker-compose.dev.yml up -d
```

#### 3. Create Basic Backend Structure

```bash
cd backend/app

# Create main.py
cat > main.py << 'EOF'
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.utils.database import connect_to_databases, close_database_connections
from app.api.routes import users, agents, chat, variables

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_databases()
    yield
    # Shutdown
    await close_database_connections()

app = FastAPI(
    title="AI Agent Platform API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(users.router)
app.include_router(agents.router)
app.include_router(chat.router)
app.include_router(variables.router)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
EOF

# Create config.py
cat > config.py << 'EOF'
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Database
    MONGODB_URI: str
    MONGODB_DATABASE: str = "ai_agent_platform"
    ELASTICSEARCH_URL: str
    QDRANT_URL: str
    
    # Auth
    LOGTO_ENDPOINT: str
    
    # Model Providers
    OPENAI_API_KEY: str
    ANTHROPIC_API_KEY: str
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # Security
    ALLOWED_ORIGINS: str = "http://localhost:3000"
    
    class Config:
        env_file = ".env"

settings = Settings()
EOF
```

#### 4. Setup Frontend

```bash
cd ../../frontend

# Create Next.js app
npx create-next-app@latest . --typescript --tailwind --app --no-src-dir

# Install dependencies
npm install @logto/next
npm install @tanstack/react-query
npm install reactflow
npm install @monaco-editor/react
npm install lucide-react

# Install shadcn/ui
npx shadcn-ui@latest init
```

#### 5. Setup LogTo

**Option A: Cloud** (Recommended for MVP)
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

---

## Development Workflow

### Backend Development

```bash
# Activate venv
cd backend
source venv/bin/activate

# Run with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd frontend
npm run dev
# Opens at http://localhost:3000
```

### Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

---

## Key Implementation Priorities

### Phase 1: MVP Foundation (Weeks 1-8)

#### Week 1-2: Core Infrastructure
- [x] Project structure setup
- [ ] Database connections (MongoDB, ElasticSearch, Qdrant)
- [ ] LogTo JWT verification in backend
- [ ] User sync endpoint (`POST /api/users/sync`)
- [ ] Basic CRUD for agents (`/api/agents`)
- [ ] Health check endpoints

**Deliverable:** Backend API can verify tokens and create/list agents

#### Week 3-4: Agent Runtime & Variables
- [ ] Variable service implementation
- [ ] Variable interpolation in prompts
- [ ] LangGraph basic agent execution
- [ ] OpenAI integration (first provider)
- [ ] WebSocket chat endpoint (`/ws/chat/{agent_id}`)
- [ ] Streaming response implementation

**Deliverable:** Can chat with a simple agent via WebSocket

#### Week 5-6: Social Analytics MCP
- [ ] MCP server template
- [ ] Social analytics tools (Instagram insights)
- [ ] Integration with existing FastAPI service
- [ ] User profile mapping (role → Instagram profile)
- [ ] Agent with MCP tool execution

**Deliverable:** Social Analytics Expert agent works end-to-end

#### Week 7-8: Management UI
- [ ] LogTo integration in Next.js
- [ ] Agent list/create/edit pages
- [ ] Variable editor component
- [ ] Prompt editor with Monaco
- [ ] Document upload UI
- [ ] Basic monitoring dashboard

**Deliverable:** Admins can create and configure agents via UI

### Phase 2: Enhancement (Weeks 9-14)
- [ ] RAG pipeline for documents
- [ ] Multi-model provider support (Anthropic, Ollama)
- [ ] Workflow builder UI (React Flow)
- [ ] Multi-agent workflows
- [ ] Session variable management
- [ ] Conversation history & search

### Phase 3: SDK & Polish (Weeks 15-18)
- [ ] TypeScript SDK package
- [ ] React Native SDK (if needed)
- [ ] Rate limiting
- [ ] Comprehensive error handling
- [ ] Performance optimization
- [ ] Production deployment

---

## API Reference (Key Endpoints)

### Authentication
```
POST   /api/users/sync              # Sync user from LogTo to backend
GET    /api/users/me                # Get current user info
```

### Agents
```
GET    /api/agents                  # List accessible agents
POST   /api/agents                  # Create agent (admin)
GET    /api/agents/{id}             # Get agent details
PUT    /api/agents/{id}             # Update agent (admin)
DELETE /api/agents/{id}             # Delete agent (admin)
GET    /api/agents/{id}/preview     # Preview prompt with variables
```

### Variables
```
GET    /api/variables/user/me       # Get my variables
PUT    /api/variables/user/me       # Update my variables
GET    /api/variables/agent/{id}    # Get agent variables
PUT    /api/variables/agent/{id}    # Update agent variables (admin)
GET    /api/variables/organization  # Get org variables
PUT    /api/variables/organization  # Update org variables (admin)
```

### Conversations
```
GET    /api/conversations           # List my conversations
GET    /api/conversations/{id}      # Get conversation details
DELETE /api/conversations/{id}      # Delete conversation
```

### Documents
```
GET    /api/documents               # List documents (filtered by access)
POST   /api/documents               # Upload document
DELETE /api/documents/{id}          # Delete document
```

### Chat
```
WS     /ws/chat/{agent_id}?token={jwt}  # WebSocket chat endpoint
```

### Admin
```
POST   /api/admin/users/{id}/assign-agents  # Assign agents to user
PATCH  /api/admin/users/{id}/role           # Update user role
PATCH  /api/admin/users/{id}/profile-mappings  # Set social profiles
```

---

## WebSocket Protocol

### Client → Server

**Start Conversation:**
```json
{
    "message": "Show me my Instagram insights",
    "conversation_id": null  // null for new conversation
}
```

**Continue Conversation:**
```json
{
    "message": "What about last week?",
    "conversation_id": "conv_123"
}
```

### Server → Client

**Conversation Started:**
```json
{
    "type": "conversation_started",
    "conversation_id": "conv_123"
}
```

**Streaming Chunk:**
```json
{
    "type": "chunk",
    "content": "Your Instagram engagement rate is ",
    "conversation_id": "conv_123"
}
```

**Completion:**
```json
{
    "type": "complete",
    "conversation_id": "conv_123"
}
```

**Error:**
```json
{
    "type": "error",
    "message": "Missing required variable: instagram_profile_id"
}
```

---

## Code Examples

### Creating an Agent (Python)

```python
from app.models.agent import AgentConfig, ModelConfig, ToolConfig

agent = AgentConfig(
    name="Social Analytics Expert",
    type="single",
    system_prompt_template="""
You are a social media analytics expert for {{organization.company_name}}.
User: {{user.name}} ({{user.industry}})
Today: {{system.current_date}}

Help {{user.name}} understand their Instagram performance.
Instagram Profile: {{user.instagram_profile_id}}
""",
    model_config=ModelConfig(
        provider="openai",
        model="gpt-4-turbo-preview",
        temperature=0.7
    ),
    tools=[
        ToolConfig(
            type="mcp_server",
            name="social_analytics",
            config={"url": "http://mcp-social:8000"}
        )
    ],
    required_user_variables=["name", "instagram_profile_id"],
    optional_user_variables=["industry", "target_audience"]
)

# Save to MongoDB
result = await agents_collection.insert_one(agent.dict())
```

### Using the SDK (TypeScript)

```typescript
import { AgentClient } from '@your-company/agent-sdk';

// Initialize
const client = new AgentClient(
    {
        apiUrl: 'http://localhost:8000',
        onTokenExpired: async () => {
            // Refresh token logic
            return await refreshLogToToken();
        }
    },
    accessToken
);

// Connect to agent
await client.connect('social-analytics-agent');

// Send message and stream response
const stream = await client.sendMessage(
    "What's my engagement rate this month?"
);

for await (const chunk of stream) {
    if (chunk.type === 'content') {
        console.log(chunk.content);
    }
}
```

---

## Testing Strategy

### Unit Tests
- Variable interpolation
- JWT verification
- Model provider routing
- RAG retrieval

### Integration Tests
- End-to-end agent execution
- WebSocket communication
- MCP tool calling
- Database operations

### Load Tests
- Concurrent WebSocket connections
- Message throughput
- Variable resolution performance

---

## Security Checklist

- [ ] JWT signature verification with LogTo public keys
- [ ] Check token expiration on every request
- [ ] Enforce user permissions (role-based access)
- [ ] Validate conversation ownership before access
- [ ] Sanitize user inputs
- [ ] Rate limit API endpoints (60 req/min default)
- [ ] Rate limit WebSocket connections (100 concurrent max)
- [ ] Secure MCP server communication
- [ ] Encrypt sensitive variables (mark as `secret: true`)
- [ ] Audit log all admin actions
- [ ] HTTPS in production
- [ ] Environment variable validation

---

## Deployment

### Development
```bash
docker-compose -f docker-compose.dev.yml up
```

### Production (Hetzner)
1. Provision servers (API, databases, MCP)
2. Setup Traefik as reverse proxy
3. Configure SSL certificates (Let's Encrypt)
4. Deploy via Docker Compose or Kubernetes
5. Setup monitoring (Prometheus + Grafana)
6. Configure backups (MongoDB, Qdrant)

---

## Common Commands

```bash
# Backend
uvicorn app.main:app --reload
pytest
black app/  # Code formatting
mypy app/   # Type checking

# Frontend
npm run dev
npm run build
npm run lint

# Docker
docker-compose up -d
docker-compose logs -f api
docker-compose down

# Database
mongosh mongodb://localhost:27017/ai_agent_platform
curl http://localhost:9200/_cat/indices
curl http://localhost:6333/collections
```

---

## Troubleshooting

### "Token verification failed"
- Check LogTo endpoint is correct
- Verify JWKS is accessible: `curl https://your-logto.com/oidc/jwks`
- Ensure token hasn't expired

### "Agent not found"
- Verify agent_id exists in MongoDB
- Check user has access: `user.agent_access` includes agent_id

### "Variable not found"
- Check variable scope and key
- Use `/api/variables/preview` to debug
- Ensure required variables are set

### WebSocket disconnects
- Check token expiration (implement refresh)
- Verify network configuration allows WebSocket
- Check rate limits

---

## Next Steps After MVP

1. **Mobile SDK** - React Native/Flutter packages
2. **Advanced Workflows** - Complex multi-agent orchestration
3. **A/B Testing** - Test different prompts/models
4. **Analytics Dashboard** - Usage metrics, agent performance
5. **Marketplace** - Share/sell custom agents
6. **Collaboration** - Multiple users on same conversation
7. **Voice Integration** - Speech-to-text for mobile
8. **Multi-language** - i18n for global deployment

---

## Resources

- **LangGraph Docs:** https://langchain-ai.github.io/langgraph/
- **LogTo Docs:** https://docs.logto.io/
- **FastAPI Docs:** https://fastapi.tiangolo.com/
- **Next.js Docs:** https://nextjs.org/docs
- **Qdrant Docs:** https://qdrant.tech/documentation/
- **MCP Specification:** https://github.com/anthropics/mcp

---

## Team Contacts

- **CTO:** [Your contact]
- **Backend Lead:** [Contact]
- **Frontend Lead:** [Contact]
- **DevOps:** [Contact]

---

**Last Updated:** January 9, 2025
**Version:** 1.0.0

---

This document should be updated as the project evolves. All developers should reference this as the source of truth for architecture decisions.
