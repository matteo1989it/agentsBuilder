"""
AI Agent Platform - Main FastAPI Application

Provides RESTful API and WebSocket endpoints for managing AI agents,
users, conversations, and documents.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.utils.logging import setup_logging
from app.utils.database import connect_to_databases, close_database_connections
from app.api.routes import users, agents, variables, chat, documents, folders, search, mcp_servers, workflows, monitoring, nodes, conversations
from app.api.routes import settings as settings_routes
from app.api.routes import orchestrator
from app.api.routes import llm
from app.usage import routes as usage_routes
from app.middleware.rate_limit import RateLimitMiddleware

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Connect to databases, initialize services
    - Shutdown: Close database connections
    """
# Startup
    logger.info("Starting AI Agent Platform...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    try:
        await connect_to_databases()
        
        # Initialize node system
        from app.nodes import initialize_node_system
        initialize_node_system()
        logger.info("Node system initialized")

        # Initialize LiteLLM router if enabled
        if settings.USE_LITELLM:
            from app.agents.litellm_providers import configure_router, get_default_router_config
            try:
                config = get_default_router_config()
                if config["model_list"]:
                    configure_router(
                        model_configs=config["model_list"],
                        fallbacks=config["fallbacks"],
                        routing_strategy=config["routing_strategy"],
                        num_retries=config["num_retries"]
                    )
                    logger.info(f"LiteLLM router initialized with {len(config['model_list'])} model deployments")
                else:
                    logger.warning("LiteLLM enabled but no API keys configured - router not initialized")
            except Exception as e:
                logger.error(f"Failed to initialize LiteLLM router: {e}")
                # Don't fail startup, LiteLLM can work without router

        # Initialize usage tracking
        try:
            from app.utils.database import db_manager
            from app.usage.service import get_usage_service
            from app.usage.callbacks import initialize_usage_callback

            usage_service = get_usage_service(db_manager.mongodb)
            await usage_service.ensure_indexes()
            initialize_usage_callback(usage_service)
            logger.info("Usage tracking initialized")
        except Exception as e:
            logger.error(f"Failed to initialize usage tracking: {e}")
            # Don't fail startup if usage tracking fails

        logger.info("Application startup complete")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down AI Agent Platform...")
    await close_database_connections()
    logger.info("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="AI Agent Platform API",
    description="API for building and deploying custom AI agents with document access and multi-model support",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# CORS middleware
# Ensure localhost dev origins are always allowed (covers `localhost` and `127.0.0.1`).
allowed_origins = {origin.strip() for origin in settings.ALLOWED_ORIGINS.split(",") if origin.strip()}
allowed_origins.update({"http://localhost:3000", "http://127.0.0.1:3000"})

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(allowed_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Rate limiting middleware
app.add_middleware(RateLimitMiddleware)
logger.info(f"Rate limiting enabled: {settings.RATE_LIMIT_PER_MINUTE} requests/minute")


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )


# Include routers
app.include_router(users.router)
app.include_router(agents.router)
app.include_router(variables.router)
app.include_router(documents.router)
app.include_router(folders.router)
app.include_router(chat.router)
app.include_router(search.router)
app.include_router(mcp_servers.router)
app.include_router(workflows.router)
app.include_router(monitoring.router)
app.include_router(nodes.router)
app.include_router(orchestrator.router)
app.include_router(llm.router)
app.include_router(usage_routes.router)
app.include_router(settings_routes.router)
app.include_router(settings_routes.providers_router)
app.include_router(conversations.router)


# Health check endpoints
@app.get("/health", tags=["health"])
async def health_check():
    """
    Basic health check endpoint.

    Returns:
        Status OK if application is running
    """
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0"
    }


@app.get("/health/detailed", tags=["health"])
async def detailed_health_check():
    """
    Detailed health check including database connectivity.

    Returns:
        Detailed status of all services
    """
    from app.utils.database import db_manager

    health_status = {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
        "services": {}
    }

    # Check MongoDB
    try:
        await db_manager.mongodb.command('ping')
        health_status["services"]["mongodb"] = "connected"
    except Exception as e:
        health_status["services"]["mongodb"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Check ElasticSearch
    try:
        await db_manager.elasticsearch.ping()
        health_status["services"]["elasticsearch"] = "connected"
    except Exception as e:
        health_status["services"]["elasticsearch"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Check Qdrant
    try:
        db_manager.qdrant.get_collections()
        health_status["services"]["qdrant"] = "connected"
    except Exception as e:
        health_status["services"]["qdrant"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Check LiteLLM router
    if settings.USE_LITELLM:
        from app.agents.litellm_providers import get_router
        router = get_router()
        health_status["services"]["litellm"] = "configured" if router else "not configured"

    return health_status


@app.get("/", tags=["root"])
async def root():
    """
    Root endpoint.

    Returns:
        Welcome message and API information
    """
    return {
        "message": "AI Agent Platform API",
        "version": "1.0.0",
        "docs": "/docs" if settings.DEBUG else "Documentation disabled in production",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info"
    )
