from fastapi import APIRouter

from .endpoints.pdf import router as pdf_router
from .endpoints.templates import router as templates_router

api_router = APIRouter()
api_router.include_router(templates_router)
api_router.include_router(pdf_router)

__all__ = ['api_router']
