from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.modules.activity.router import router as activity_router
from app.modules.auth.router import router as auth_router
from app.modules.comments.router import router as comments_router
from app.modules.home.router import router as home_router
from app.modules.internal.router import router as internal_router
from app.modules.memberships.router import router as members_router
from app.modules.organizations.router import router as organizations_router
from app.modules.planning.router import router as planning_router
from app.modules.projects.router import router as projects_router
from app.modules.tasks.router import router as tasks_router
from app.modules.teams.router import router as teams_router
from app.modules.time_entries.router import router as time_router
from app.modules.analysis.router import router as analysis_router
from app.modules.users.router import router as users_router
from app.modules.workflows.router import router as workflow_router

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
app.include_router(planning_router)
app.include_router(projects_router)
app.include_router(tasks_router)
app.include_router(workflow_router)
app.include_router(time_router)
app.include_router(analysis_router)
app.include_router(comments_router)
app.include_router(activity_router)
app.include_router(home_router)

# INTERNAL (rag-api only)

app.include_router(internal_router)
