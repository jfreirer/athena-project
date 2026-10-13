import uvicorn

from app.core.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.domain_api_host,
        port=settings.domain_api_port,
        reload=True,
    )
