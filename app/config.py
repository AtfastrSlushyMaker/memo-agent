from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="MEMO_",
        extra="ignore",
    )

    agent_environment: str = "development"
    agent_version: str = "0.1.0"
    backend_base_url: str = "http://localhost:8089"
    agent_token_secret: str = ""
    agent_token_issuer: str = "memo-backend"
    agent_token_audience: str = "memo-agent"
    agent_token_algorithm: str = "HS256"
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "llama-3.3-70b-versatile"
    agent_max_tool_rounds: int = 4
    request_timeout_seconds: float = 12.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
