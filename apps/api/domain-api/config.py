from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    domain_api_host: str = ""
    domain_api_port: int = 0
    domain_api_name: str = ""
    debug: bool = False
    domain_api_version: str = ""
    database_url: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

settings = Settings()
