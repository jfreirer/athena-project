from fastapi import APIRouter

from app.modules.auth.dependencies import CurrentUser

from .schemas import UserRead

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.get("/me", response_model=UserRead)
async def read_current_user(current_user: CurrentUser):
    return current_user
