from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "InvoiceGuard AI"
    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"
    database_url: str = "sqlite:///./data/invoiceguard.db"
    upload_dir: str = "./storage"
    max_file_mb: int = 12
    max_pdf_pages: int = 20
    allow_demo_without_ai: bool = True
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # The project-local .env should win over unrelated Windows user variables.
        # Deployment environments without a .env still use their process env vars.
        return (init_settings, dotenv_settings, env_settings, file_secret_settings)

    @property
    def storage_path(self) -> Path:
        return Path(self.upload_dir).resolve()

    @property
    def cors_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
