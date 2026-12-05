from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class BotSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str
    backend_api_url: str = "http://127.0.0.1:8000/api/v1"


@lru_cache
def get_bot_settings() -> BotSettings:
    return BotSettings()