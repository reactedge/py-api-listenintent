from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    frontend_url: str = Field(
        default="http://localhost:5173",
        validation_alias=AliasChoices("ALLOWED_ORIGINS", "FRONTEND_URL"),
    )
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = "gpt-4o-mini"

    def allowed_origins(self) -> list[str]:
        return [
            origin.strip() for origin in self.frontend_url.split(",") if origin.strip()
        ]


settings = Settings()
