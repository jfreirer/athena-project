from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.dependencies import DBSession
from app.modules.users.models import User

from .exceptions import InvalidToken
from .service import AuthService

# Single OAuth2 scheme for the whole API. tokenUrl is used by Swagger UI "Authorize".
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)],db: DBSession,) -> User:
    try:
        return await AuthService(db).get_user_from_token(token)
    except InvalidToken:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_active_user(current_user: Annotated[User, Depends(get_current_user)],) -> User:
    # Covers users disabled while still holding a valid token
    if current_user.disabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return current_user


CurrentUser = Annotated[User, Depends(get_current_active_user)]
