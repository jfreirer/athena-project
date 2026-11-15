from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    domain_api_host: str = ""
    domain_api_port: int = 0
    domain_api_name: str = ""
    domain_api_version: str = ""
    debug: bool = False
    database_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Authentication (JWT). The secret key is required: generate it with `openssl rand -hex 32`
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # Token of the internal endpoints (/internal/*) called by rag-api. Without it,
    # every internal request is rejected
    internal_api_token: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8"
    )

    @property
    def cors_origins_list(self) -> list[str]:
            return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
