from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from sqlalchemy import text
from config import settings

app = FastAPI(
    title=settings.domain_api_name,
    version=settings.domain_api_version,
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
    return {"app_name": settings.domain_api_name, "version": settings.domain_api_version}

@app.get("/organizations")
async def get_organizations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM core.organizations"))
    rows = result.mappings().all()
    return {"organizations": [dict(row) for row in rows]}
