from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import get_db
from models import Organization
from schemas import OrganizationCreate, OrganizationRead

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

##### GLOBAL CHECKS

@app.get("/")
def read_root():
    return {"message": "Hello from domain-api!"}

@app.get("/health")
def health_check():
    return {"status": "ok", "debug": settings.debug}

@app.get("/config")
def get_config():
    return {"app_name": settings.domain_api_name, "version": settings.domain_api_version}


##### ORGANIZATIONS

@app.get("/organizations", response_model=list[OrganizationRead])
async def get_organizations(db: AsyncSession = Depends(get_db)):  # noqa: B008
    result = await db.execute(select(Organization))
    return result.scalars().all()

@app.post("/organizations", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED,)
async def create_organization(payload: OrganizationCreate, db: AsyncSession = Depends(get_db)): # noqa: B008
    organization = Organization(name=payload.name, domain=payload.domain)
    db.add(organization)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"An organization with domain '{payload.domain}' already exists.")
    await db.refresh(organization)
    return organization

@app.put("/organizations/{organization_id}", response_model=OrganizationRead)
async def update_organization(organization_id: int, payload: OrganizationCreate, db: AsyncSession = Depends(get_db)): # noqa: B008
    organization = await db.get(Organization, organization_id)
    if not organization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    organization.name = payload.name
    organization.domain = payload.domain
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"An organization with domain '{payload.domain}' already exists.")
    await db.refresh(organization)
    return organization

@app.delete("/organizations/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(organization_id: int, db: AsyncSession = Depends(get_db)): # noqa: B008
    organization = await db.get(Organization, organization_id)
    if not organization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    await db.delete(organization)
    await db.commit()


##### USERS
