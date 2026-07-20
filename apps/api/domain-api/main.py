from fastapi import FastAPI
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )
    
    app_name: str = "Domain API"
    debug: bool = False
    database_url: str = "postgresql://localhost/athena"
    api_version: str = "0.1.0"


settings = Settings()


app = FastAPI(
    title=settings.app_name,
    version=settings.api_version,
    debug=settings.debug
)

@app.get("/")
def read_root():
    return {"message": "Hello from domain-api!"}

@app.get("/health")
def health_check():
    return {"status": "ok", "debug": settings.debug}

@app.get("/config")
def get_config():
    return {"app_name": settings.app_name, "version": settings.api_version}
