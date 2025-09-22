from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import api_router
from .schemas import HealthResponse
from .settings import settings


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins or ['*'],
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*']
    )

    @app.get('/health', response_model=HealthResponse, tags=['system'])
    async def health() -> HealthResponse:  # pragma: no cover - trivial endpoint
        return HealthResponse()

    app.include_router(api_router, prefix=settings.api_prefix)

    return app


app = create_app()
