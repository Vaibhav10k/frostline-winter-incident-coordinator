"""Frostline Backend - FastAPI Application."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Mangum for Lambda support (optional import)
try:
    from mangum import Mangum
except ImportError:
    Mangum = None

from .config import get_settings
from .api.routes import router, init_services
from .services.incident_service import IncidentService
from .services.duplicate_service import DuplicateDetectionService
from .services.priority_service import PriorityService
from .persistence.sqlite import SQLiteIncidentRepository, SQLiteStatusHistoryRepository
from .persistence.dynamodb import DynamoDBIncidentRepository, DynamoDBStatusHistoryRepository
from .providers.local_mock import LocalMockProvider
from .providers.bedrock import BedrockProvider
from .providers.base import AIProvider
from .persistence.base import IncidentRepository, StatusHistoryRepository
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api.schemas import ErrorResponse, ErrorDetail


settings = get_settings()


# Global exception handlers
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Format all HTTP exceptions consistently."""
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=ErrorDetail(
                code="HTTP_ERROR",
                message=str(exc.detail),
            )
        ).model_dump(),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Format validation errors consistently."""
    return JSONResponse(
        status_code=400,
        content=ErrorResponse(
            error=ErrorDetail(
                code="VALIDATION_ERROR",
                message=str(exc),
            )
        ).model_dump(),
    )


def create_ai_provider() -> AIProvider:
    """Create AI provider based on configuration."""
    if settings.ai_provider == "bedrock":
        return BedrockProvider(region=settings.aws_region)
    return LocalMockProvider()


def create_incident_repo() -> IncidentRepository:
    """Create incident repository based on environment."""
    if settings.environment == "production" and settings.dynamodb_endpoint:
        # Use DynamoDB in production with endpoint configured
        return DynamoDBIncidentRepository()
    return SQLiteIncidentRepository()


def create_history_repo() -> StatusHistoryRepository:
    """Create status history repository based on environment."""
    if settings.environment == "production" and settings.dynamodb_endpoint:
        return DynamoDBStatusHistoryRepository()
    return SQLiteStatusHistoryRepository()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    ai_provider = create_ai_provider()
    incident_repo = create_incident_repo()
    history_repo = create_history_repo()

    duplicate_service = DuplicateDetectionService(
        ai_provider=ai_provider,
        threshold=settings.duplicate_threshold,
    )
    priority_service = PriorityService()

    incident_service = IncidentService(
        incident_repo=incident_repo,
        history_repo=history_repo,
        ai_provider=ai_provider,
        duplicate_service=duplicate_service,
        priority_service=priority_service,
    )

    init_services(incident_service, duplicate_service)

    # Health check AI provider
    healthy = await ai_provider.health_check()
    if not healthy:
        print(f"WARNING: AI provider '{settings.ai_provider}' health check failed")

    print(f"Frostline backend started (env={settings.environment}, ai={settings.ai_provider})")

    yield

    # Shutdown
    print("Frostline backend shutting down")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title="Frostline API",
        description="Campus Winter Incident Coordinator API",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Exception handlers
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routes
    app.include_router(router)

    return app


app = create_app()

# Lambda handler for AWS SAM
if Mangum:
    handler = Mangum(app, lifespan="auto")
else:
    handler = None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )