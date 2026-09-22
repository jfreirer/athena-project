import uvicorn
from config import settings

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.rag_api_host,
        port=settings.rag_api_port,
        reload=True,
    )
