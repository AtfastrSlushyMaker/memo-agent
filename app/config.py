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


@lru_cache
def get_settings() -> Settings:
    return Settings()
