from __future__ import annotations

import base64
from html import escape
from textwrap import dedent
from typing import Any, Dict, Iterable, List, Sequence

from ..schemas import (
    BlockSpacing,
    BlockStyleOverride,
    PagePaddingModel,
    RenderPdfRequest,
    RenderPdfResponse,
    TemplateDetail,
    TemplateHeaderSettings,
    TemplateSection,
)
from ..template_loader import load_template

try:  # pragma: no cover - optional dependency
    from playwright.async_api import Error as PlaywrightError, async_playwright

    PLAYWRIGHT_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    async_playwright = None
    PlaywrightError = Exception  # type: ignore
    PLAYWRIGHT_AVAILABLE = False


DEFAULT_BASE_STYLES = dedent(
    """
    :root {
      color-scheme: light;
      background-color: #f8fafc;
      color: #1b1d21;
      font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }

    body {
      margin: 0;
      padding: 24px;
      min-height: 100vh;
      background: linear-gradient(180deg, #f8fafc 0%, #e2e8f0 100%);
    }

    .document-shell {
      display: flex;
      flex-direction: column;
      gap: 24px;
      align-items: center;
    }

    .print-page {
      width: min(100%, 210mm);
      height: 297mm;
      margin: 0 auto;
      background: white;
      box-shadow: 0 12px 32px rgba(15, 23, 42, 0.12);
      padding: 36px;
      display: flex;
      flex-direction: column;
      gap: 24px;
      page-break-after: always;
      position: relative;
      overflow: hidden;
      box-sizing: border-box;
    }

    .print-page:last-of-type {
      page-break-after: auto;
    }

    .print-header {
      border-bottom: 1px solid rgba(148, 163, 184, 0.32);
      padding-bottom: 18px;
      margin-bottom: 24px;
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
    }

    .print-title {
      font-size: 28px;
      font-weight: 700;
      margin: 0;
    }

    .print-subtitle {
      margin: 4px 0 0;
      font-size: 13px;
      color: #475569;
    }

    .print-page-number {
      font-size: 11px;
      color: rgba(71, 85, 105, 0.9);
      font-weight: 600;
    }

    .print-page-number-secondary {
      align-self: flex-end;
      font-size: 11px;
      color: rgba(71, 85, 105, 0.7);
      font-weight: 500;
      margin-bottom: 12px;
    }

    .print-content {
      display: flex;
      flex-direction: column;
      gap: 0;
      flex: 1 1 auto;
      overflow: hidden;
    }

    .overflow-warning {
      position: absolute;
      bottom: 12px;
      left: 16px;
      right: 16px;
      padding: 10px 12px;
      border-radius: 8px;
      background: rgba(220, 38, 38, 0.08);
      border: 1px solid rgba(220, 38, 38, 0.2);
      color: #b91c1c;
      font-size: 11px;
      font-weight: 600;
      text-align: center;
    }

    .print-section {
      display: flex;
      flex-direction: column;
      gap: 0;
    }

    .section-title {
      font-size: calc(15px * var(--font-scale, 1));
      font-weight: 700;
      color: #2563eb;
      margin: 0;
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }

    .section-description {
      font-size: calc(12px * var(--font-scale, 1));
      color: rgba(71, 85, 105, 0.85);
      margin: 0;
    }

    .section-body {
      display: flex;
      flex-direction: column;
      gap: 0;
    }

    .section-block {
      display: flex;
      flex-direction: column;
      gap: 6px;
      border-left: 3px solid rgba(37, 99, 235, 0.18);
      padding: 12px;
      border-radius: 12px;
      background: rgba(248, 250, 252, 0.8);
      color: var(--block-text-color, #1b1d21);
    }

    .block-title {
      font-size: calc(13px * var(--block-font-scale, 1));
      font-weight: 600;
      margin: 0;
      color: var(--block-text-color, #475569);
    }

    .block-text {
      font-size: calc(12.5px * var(--block-font-scale, 1));
      line-height: 1.6;
      margin: 0;
      white-space: pre-line;
    }

    .block-list {
      margin: 0;
      padding-left: 18px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .block-list li {
      font-size: calc(12.5px * var(--block-font-scale, 1));
      line-height: 1.6;
      color: inherit;
    }

    @page {
      size: A4;
      margin: 0;
    }

    @media print {
      body {
        background: white;
        padding: 0;
      }

      .print-page {
        box-shadow: none;
        margin: 0;
        width: 210mm;
      }
    }
    """
)

PDF_STYLE_OVERRIDES = dedent(
    """
    .print-page {
      height: auto;
      min-height: 297mm;
      overflow: visible;
    }

    .print-content {
      overflow: visible;
    }
    """
)


PLAYWRIGHT_MISSING_MESSAGE = (
    "Playwright 의존성이 설치되지 않았습니다. "
    "`poetry install --with pdf` 실행 후 `poetry run playwright install chromium`을 수행해주세요."
)

PLAYWRIGHT_RUNTIME_MESSAGE = (
    "Playwright PDF 렌더링 중 오류가 발생했습니다. "
    "브라우저 설치 상태를 확인하거나 다시 시도해주세요."
)


DEFAULT_TEXT_COLOR = "#1b1d21"


async def generate_pdf(payload: RenderPdfRequest) -> RenderPdfResponse:
    if not PLAYWRIGHT_AVAILABLE:
        return RenderPdfResponse(status="pending", message=PLAYWRIGHT_MISSING_MESSAGE)

    template = load_template(payload.template_id)
    overrides = payload.overrides or {}
    page_padding = payload.page_padding or PagePaddingModel()
    header_settings = payload.header or TemplateHeaderSettings()
    html = payload.html or build_html_document(
        template, payload.content, overrides, page_padding, header_settings
    )

    try:
        pdf_bytes = await render_html_to_pdf(html, template.meta)
    except PlaywrightError as error:  # pragma: no cover - runtime dependency
        details = getattr(error, "message", str(error))
        message = f"{PLAYWRIGHT_RUNTIME_MESSAGE}\n원인: {details}"
        return RenderPdfResponse(status="pending", message=message)
    except Exception as error:  # pragma: no cover - defensive
        return RenderPdfResponse(status="pending", message=str(error))

    pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
    return RenderPdfResponse(
        status="ok", message="PDF 생성이 완료되었습니다.", pdf_base64=pdf_base64
    )


def build_html_document(
    template: TemplateDetail,
    content: Dict[str, Dict[str, Any]],
    overrides: Dict[str, BlockStyleOverride],
    page_padding: PagePaddingModel,
    header_settings: TemplateHeaderSettings,
) -> str:
    sections = template.sections
    pages = split_sections(sections, [])
    if not pages:
        pages = [list(sections)]

    page_blocks = [
        render_page(
            index,
            page_sections,
            template,
            content,
            overrides,
            page_padding,
            header_settings,
        )
        for index, page_sections in enumerate(pages, start=1)
    ]

    head_styles = "\n".join([DEFAULT_BASE_STYLES, template.styles, PDF_STYLE_OVERRIDES])

    return (
        "<!DOCTYPE html>"
        '<html lang="ko">'
        "<head>"
        '<meta charset="utf-8" />'
        f"<title>{escape(template.name)}</title>"
        "<style>"
        f"{head_styles}"
        "</style>"
        "</head>"
        "<body>"
        '<div class="document-shell">'
        f"{''.join(page_blocks)}"
        "</div>"
        "</body>"
        "</html>"
    )


def render_page(
    index: int,
    sections: Sequence[TemplateSection],
    template: TemplateDetail,
    content: Dict[str, Dict[str, Any]],
    overrides: Dict[str, BlockStyleOverride],
    page_padding: PagePaddingModel,
    header_settings: TemplateHeaderSettings,
) -> str:
    section_blocks = "".join(
        render_section(section, content, overrides) for section in sections
    )

    meta = template.meta or {}
    effective_title = (
        header_settings.title or meta.get("headerTitle")
    ) or template.name
    effective_subtitle = (
        header_settings.subtitle or meta.get("headerSubtitle") or template.description
    )
    show_header = header_settings.show_header
    if show_header is None:
        show_header = meta.get("showHeader", True)
    if show_header is None:
        show_header = True

    return (
        '<div class="print-page" '
        f'style="padding: {page_padding.top}px {page_padding.right}px {page_padding.bottom}px {page_padding.left}px"'
        ">"
        f"{render_header(index, show_header, effective_title, effective_subtitle)}"
        '<main class="print-content">'
        f"{section_blocks or render_empty_state()}"
        "</main>"
        "</div>"
    )


def render_header(
    index: int, show_header: bool, title: str, subtitle: str | None
) -> str:
    if index == 1:
        if show_header:
            subtitle_html = (
                f'<p class="print-subtitle">{escape(subtitle)}</p>' if subtitle else ""
            )
            return (
                '<header class="print-header">'
                "<div>"
                f'<p class="print-title">{escape(title)}</p>'
                f"{subtitle_html}"
                "</div>"
                f'<span class="print-page-number">Page {index}</span>'
                "</header>"
            )
        return f'<div class="print-page-number-secondary">Page {index}</div>'
    return f'<div class="print-page-number-secondary">Page {index}</div>'


def render_empty_state() -> str:
    return (
        '<div class="print-section">'
        '<p class="block-text">입력된 내용이 없습니다.</p>'
        "</div>"
    )


def build_block_style(block_id: str, overrides: Dict[str, BlockStyleOverride]) -> str:
    override = overrides.get(block_id)
    print(override)
    font_scale = getattr(override, "font_scale", None) or 1.0
    text_color = getattr(override, "text_color", None) or DEFAULT_TEXT_COLOR
    spacing: BlockSpacing = getattr(override, "spacing", None) or BlockSpacing()

    style_parts = [
        f"--block-font-scale: {font_scale}",
        f"--block-text-color: {escape(text_color)}",
        f"margin-top: {spacing.top}px",
        f"margin-bottom: {spacing.bottom}px",
    ]

    return " ".join(style_parts)


def render_section(
    section: TemplateSection,
    content: Dict[str, Dict[str, Any]],
    overrides: Dict[str, BlockStyleOverride],
) -> str:
    section_content = content.get(section.id, {})
    blocks = []

    for field in section.fields:
        raw_value = section_content.get(field.id)
        block_id = f"{section.id}.{field.id}"
        print("block_id:",block_id)
        print("overrides:",overrides)
        style_attr = build_block_style(block_id, overrides)
        if field.type == "list":
            items = normalize_list(raw_value)
            if not items:
                continue
            list_items = "".join(f"<li>{escape(item)}</li>" for item in items)
            block_body = f'<ul class="block-list">{list_items}</ul>'
        else:
            text = normalize_text(raw_value)
            if text is None:
                continue
            block_body = f'<p class="block-text">{text}</p>'

        blocks.append(
            f'<div class="section-block" data-block-id="{block_id}" style="{style_attr}">'  # noqa: E501
            f'<h3 class="block-title">{escape(field.label)}</h3>'
            f"{block_body}"
            "</div>"
        )

    if not blocks:
        return ""

    description_html = (
        f'<p class="section-description">{escape(section.description or "")}</p>'
        if section.description
        else ""
    )

    return (
        '<section class="print-section">'
        f'<h2 class="section-title">{escape(section.title)}</h2>'
        f"{description_html}"
        '<div class="section-body">'
        f"{''.join(blocks)}"
        "</div>"
        "</section>"
    )


def normalize_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split("\n") if item.strip()]
    return []


def normalize_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        escaped = escape(value)
        return escaped.replace("\n", "<br />")
    return escape(str(value))


def split_sections(
    sections: Sequence[TemplateSection], page_breaks: Iterable[str]
) -> List[List[TemplateSection]]:
    if not sections:
        return []

    break_set = set(page_breaks)
    pages: List[List[TemplateSection]] = []
    current: List[TemplateSection] = []

    for section in sections:
        current.append(section)
        if section.id in break_set:
            pages.append(current)
            current = []

    if current:
        pages.append(current)

    return pages


async def render_html_to_pdf(html: str, meta: Dict[str, Any] | None) -> bytes:
    if async_playwright is None:  # pragma: no cover - optional dependency
        raise RuntimeError(PLAYWRIGHT_MISSING_MESSAGE)

    pdf_format = resolve_page_format(meta)

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html, wait_until="networkidle")
        pdf_bytes = await page.pdf(
            format=pdf_format,
            margin={key: "0" for key in ["top", "bottom", "left", "right"]},
            print_background=True,
        )
        await browser.close()
        return pdf_bytes


def resolve_page_format(meta: Dict[str, Any] | None) -> str:
    if not meta:
        return "A4"
    page_meta = meta.get("page") if isinstance(meta, dict) else None
    if not isinstance(page_meta, dict):
        return "A4"
    size = page_meta.get("size")
    if isinstance(size, str) and size.strip():
        return size.strip().upper()
    return "A4"
