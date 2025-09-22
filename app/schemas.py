from __future__ import annotations

from typing import Any, Dict, List, Literal, Sequence

from pydantic import BaseModel, ConfigDict, Field


class TemplateField(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    label: str
    type: Literal['text', 'textarea', 'list']
    placeholder: str | None = None
    max_length: int | None = Field(default=None, alias='maxLength')
    helper_text: str | None = Field(default=None, alias='helperText')


class TemplateSection(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    title: str
    description: str | None = None
    layout: Literal['single', 'split'] | None = None
    fields: Sequence[TemplateField] = Field(default_factory=list)


TemplateContent = Dict[str, Dict[str, str | List[str]]]


class TemplateSummary(BaseModel):
    id: str
    name: str
    description: str
    tags: List[str] = Field(default_factory=list)
    preview_colors: List[str] = Field(default_factory=list, alias='previewColors')
    updated_at: str | None = Field(default=None, alias='updatedAt')


class TemplateDetail(TemplateSummary):
    sections: Sequence[TemplateSection] = Field(default_factory=list)
    default_content: TemplateContent = Field(default_factory=dict, alias='defaultContent')
    styles: str
    meta: Dict[str, Any] | None = None


class TemplateListResponse(BaseModel):
    templates: List[TemplateSummary]


class TemplateHeaderSettings(BaseModel):
    title: str | None = None
    subtitle: str | None = None
    show_header: bool | None = Field(default=None, alias='showHeader')


class BlockSpacing(BaseModel):
    top: float = 8
    bottom: float = 8


class BlockStyleOverride(BaseModel):
    font_scale: float | None = Field(default=None, alias='fontScale')
    text_color: str | None = Field(default=None, alias='textColor')
    spacing: BlockSpacing | None = None


class PagePaddingModel(BaseModel):
    top: float = 36
    right: float = 36
    bottom: float = 36
    left: float = 36


class RenderPdfRequest(BaseModel):
    template_id: str = Field(alias='templateId')
    content: TemplateContent
    html: str | None = None
    overrides: Dict[str, BlockStyleOverride] | None = None
    page_padding: PagePaddingModel | None = Field(default=None, alias='pagePadding')
    header: TemplateHeaderSettings | None = None


class RenderPdfResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: Literal['ok', 'pending'] = 'pending'
    message: str | None = None
    pdf_base64: str | None = Field(default=None, alias='pdfBase64')


class HealthResponse(BaseModel):
    status: str = 'ok'
    version: str = '0.1.0'
