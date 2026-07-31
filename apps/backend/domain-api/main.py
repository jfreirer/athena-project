from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import get_db
from models import Organization
from schemas import OrganizationRead

app = FastAPI(
    title=settings.domain_api_name,
    version=settings.domain_api_version,
    debug=settings.debug
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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

@app.get("/organizations", response_model=list[OrganizationRead])
async def get_organizations(db: AsyncSession = Depends(get_db)):  # noqa: B008
    result = await db.execute(select(Organization))
    return result.scalars().all()
