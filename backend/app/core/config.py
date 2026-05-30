from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TriageIQ"
    api_prefix: str = "/api"
    environment: str = "development"
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    database_url: str = "postgresql+psycopg://triageiq:triageiq@postgres:5432/triageiq"
    test_database_url: str = "sqlite+pysqlite:///:memory:"

    qdrant_url: str = "http://qdrant:6333"
    qdrant_api_key: str | None = None
    document_collection: str = "triageiq_documents"
    incident_collection: str = "triageiq_incidents"
    embedding_dimensions: int = 384

    llm_provider: str = "mock"
    llm_model: str = "gpt-4.1-mini"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    ollama_url: str = "http://ollama:11434"
    ollama_model: str = "llama3.1"
    llm_timeout_seconds: int = 45

    whisper_model: str = "base"
    whisper_device: str = "cpu"
    upload_dir: str = "/tmp/triageiq_uploads"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
