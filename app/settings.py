from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "My Resume Backend"
    api_prefix: str = ""
    allowed_origins: List[str] = ["*"]
    templates_dir: Path | None = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def resolved_templates_dir(self) -> Path:
        if self.templates_dir:
            return Path(self.templates_dir).resolve()
        return Path(__file__).resolve().parents[2] / "templates"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
