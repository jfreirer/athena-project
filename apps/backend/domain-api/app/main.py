from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.modules.auth.router import router as auth_router
from app.modules.memberships.router import router as members_router
from app.modules.organizations.router import router as organizations_router
from app.modules.projects.router import router as projects_router
from app.modules.teams.router import router as teams_router
from app.modules.users.router import router as users_router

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


# GLOBAL CHECKS

@app.get("/")
def read_root():
    return {"message": "Hello from domain-api!"}

@app.get("/health")
def health_check():
    return {"status": "ok", "debug": settings.debug}

@app.get("/config")
def get_config():
    return {"app_name": settings.domain_api_name, "version": settings.domain_api_version}


# DOMAIN MODULES

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(organizations_router)
app.include_router(members_router)
app.include_router(teams_router)
app.include_router(projects_router)
