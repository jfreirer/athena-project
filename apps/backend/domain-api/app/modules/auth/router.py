from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.dependencies import DBSession

from .exceptions import InvalidCredentials
from .schemas import Token
from .service import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post("/token")
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DBSession,
) -> Token:
    """OAuth2 password flow. The `username` form field must contain the user's email."""
    service = AuthService(db)
    try:
        user = await service.authenticate(form_data.username, form_data.password)
    except InvalidCredentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Persists the password hash upgrade, if authenticate() performed one
    await db.commit()
    return service.create_access_token(user)
