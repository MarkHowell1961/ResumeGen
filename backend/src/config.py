from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    host: str = "127.0.0.1"
    port: int = 8765
    debug: bool = False

    # Database
    database_path: Path = Path("../data/resumegen.db")

    # Data directories
    data_dir: Path = Path("../data")
    resumes_dir: Path = Path("../data/resumes")
    jobs_dir: Path = Path("../data/jobs")
    documents_dir: Path = Path("../data/documents")
    exports_dir: Path = Path("../data/exports")

    # OpenRouter (optional)
    openrouter_api_key: str | None = None

    # OpenCode Zen (optional)
    opencode_zen_api_key: str | None = None

    # LLM defaults
    default_llm_provider: str = "opencode-zen"
    default_model: str = "grok-code"
    default_temperature: float = 0.7
    default_max_tokens: int = 4000

    # CORS
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "tauri://localhost",
    ]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
