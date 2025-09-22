from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import List

from .schemas import TemplateDetail, TemplateSummary
from .settings import settings


def _templates_base_dir() -> Path:
    base_dir = settings.resolved_templates_dir
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir


def list_templates() -> List[TemplateSummary]:
    summaries: List[TemplateSummary] = []
    base_dir = _templates_base_dir()
    for template_dir in sorted(base_dir.iterdir()):
        if not template_dir.is_dir():
            continue
        template_file = template_dir / 'template.json'
        if not template_file.exists():
            continue
        raw = json.loads(template_file.read_text(encoding='utf-8'))
        template_id = raw.get('id') or template_dir.name
        summary_data = {
            'id': template_id,
            'name': raw.get('name', template_id.title()),
            'description': raw.get('description', ''),
            'tags': raw.get('tags', []),
            'previewColors': raw.get('previewColors', []),
            'updatedAt': raw.get('updatedAt')
        }
        summaries.append(TemplateSummary.model_validate(summary_data))
    return summaries


@lru_cache(maxsize=16)
def load_template(template_id: str) -> TemplateDetail:
    base_dir = _templates_base_dir()
    template_dir = base_dir / template_id
    template_file = template_dir / 'template.json'
    if not template_file.exists():
        raise FileNotFoundError(f'Template {template_id} not found')

    raw = json.loads(template_file.read_text(encoding='utf-8'))
    raw.setdefault('id', template_id)

    styles_path = template_dir / 'style.css'
    if styles_path.exists():
        raw['styles'] = styles_path.read_text(encoding='utf-8')
    else:
        raw['styles'] = ''

    return TemplateDetail.model_validate(raw)


def clear_template_cache() -> None:
    load_template.cache_clear()
