from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env", extra="ignore", case_sensitive=False
    )

    database_url: str
    frontend_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000"
    session_cookie: str = "factuscan_session"
    cookie_secure: bool = False
    session_hours: int = Field(default=168, ge=1, le=720)
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_queue: str = "factuscan"
    tesseract_cmd: str = "tesseract"
    storage_dir: Path = BACKEND_ROOT.parent / "storage" / "uploads"
    storage_backend: Literal["local", "database"] = "local"
    processing_mode: Literal["celery", "embedded"] = "celery"
    email_transport: Literal["smtp", "resend", "disabled"] = "smtp"
    resend_api_key: str = ""
    database_storage_limit_mb: int = Field(default=0, ge=0)
    ocr_max_pixels: int = Field(default=16_000_000, ge=1_000_000, le=25_000_000)
    max_image_pixels: int = Field(default=25_000_000, ge=1_000_000, le=25_000_000)
    max_upload_mb: int = Field(default=20, ge=1, le=100)
    max_document_pages: int = Field(default=20, ge=1, le=100)
    ocr_timeout_seconds: int = Field(default=30, ge=1, le=120)
    ml_confidence_enabled: bool = True
    ml_model_path: Path = BACKEND_ROOT.parent / "storage/models/field-confidence-v1.joblib"
    smtp_host: str = "127.0.0.1"
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    smtp_from: str = "FactuScan <invitations@factuscan.test>"
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = False
    smtp_ssl: bool = False
    invitation_hours: int = Field(default=72, ge=1, le=168)

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, value: str) -> str:
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @property
    def allowed_origins(self) -> list[str]:
        # Accept the existing comma-separated or JSON-array environment format.
        import json

        raw = self.cors_origins.strip()
        values = json.loads(raw) if raw.startswith("[") else raw.split(",")
        return list(dict.fromkeys([self.frontend_url.rstrip("/"), *[
            origin.strip().rstrip("/") for origin in values if origin.strip()
        ]]))


@lru_cache
def get_settings() -> Settings:
    return Settings()
