"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "CareerForge AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str = "dev-careerforge-ai-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Database
    DATABASE_URL: str = "sqlite:///./careerforge.db"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # File Storage
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    # AI / LLM
    LLM_PROVIDER: str = "auto"  # auto | gemini | openai | heuristic
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Embeddings
    EMBEDDING_PROVIDER: str = "auto"  # auto | sentence_transformers | tfidf
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Default Match Score Weights (must sum to 1.0)
    WEIGHT_TECHNICAL_SKILLS: float = 0.40
    WEIGHT_EXPERIENCE: float = 0.25
    WEIGHT_EDUCATION: float = 0.10
    WEIGHT_RESPONSIBILITIES: float = 0.15
    WEIGHT_KEYWORDS: float = 0.10

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def default_weights(self) -> dict[str, float]:
        return {
            "technical_skills": self.WEIGHT_TECHNICAL_SKILLS,
            "experience": self.WEIGHT_EXPERIENCE,
            "education": self.WEIGHT_EDUCATION,
            "responsibilities": self.WEIGHT_RESPONSIBILITIES,
            "keywords": self.WEIGHT_KEYWORDS,
        }


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
