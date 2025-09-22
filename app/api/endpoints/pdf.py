from fastapi import APIRouter

from ...schemas import RenderPdfRequest, RenderPdfResponse
from ...services.pdf import generate_pdf

router = APIRouter(prefix="/render", tags=["render"])


@router.post('/pdf', response_model=RenderPdfResponse)
async def render_pdf(payload: RenderPdfRequest) -> RenderPdfResponse:
    return await generate_pdf(payload)
