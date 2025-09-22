from fastapi import APIRouter, HTTPException

from ...schemas import TemplateDetail, TemplateListResponse
from ...template_loader import load_template, list_templates

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get('/', response_model=TemplateListResponse)
async def get_templates() -> TemplateListResponse:
    return TemplateListResponse(templates=list_templates())


@router.get('/{template_id}', response_model=TemplateDetail)
async def get_template(template_id: str) -> TemplateDetail:
    try:
        return load_template(template_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
