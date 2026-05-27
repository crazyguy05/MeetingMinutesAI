from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # API
    api_title: str = "MeetingMinutesAI"
    api_version: str = "0.2.0"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Auth
    jwt_secret: str = "change-me-in-production-this-must-be-a-long-random-string"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Mongo
    mongo_uri: str
    mongo_db: str = "meeting_ai"

    # AWS S3
    aws_access_key: str | None = None
    aws_secret_key: str | None = None
    aws_region: str = "us-east-1"
    aws_bucket_name: str

    # AssemblyAI
    assemblyai_api_key: str

    # OpenRouter (LLM gateway, OpenAI-compatible)
    openrouter_api_key: str
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    summarizer_model: str = "anthropic/claude-haiku-4.5"
    openrouter_referer: str = "https://github.com/yashdeshpande/MeetingMinutesAI"
    openrouter_title: str = "MeetingMinutesAI"

    # Upload limits
    max_upload_mb: int = 200
    allowed_audio_mimes: str = "audio/mpeg,audio/mp3,audio/wav,audio/x-wav,audio/mp4,audio/m4a,audio/x-m4a,audio/webm,audio/ogg"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_mimes_set(self) -> set[str]:
        return {m.strip() for m in self.allowed_audio_mimes.split(",") if m.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
