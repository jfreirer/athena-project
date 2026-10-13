from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import CurrentUser

from .exceptions import CurrentPasswordRequired, EmailAlreadyRegistered, IncorrectPassword
from .schemas import PasswordChange, ProfileUpdate, UserRead
from .service import UserService

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


def _incorrect_password() -> HTTPException:
    # Not 401: the session is valid, only the confirmation failed
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Current password is incorrect",
    )


@router.get("/me", response_model=UserRead)
async def read_current_user(current_user: CurrentUser):
    return current_user


@router.patch("/me", response_model=UserRead)
async def update_current_user(data: ProfileUpdate, current_user: CurrentUser, db: DBSession):
    """The current user edits its own profile (name, email).

    Changing the email requires ``current_password``. Roles and the account status
    cannot be changed here.
    """
    try:
        user = await UserService(db).update_profile(current_user, data)
    except CurrentPasswordRequired:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The current password is required to change the email",
        )
    except IncorrectPassword:
        raise _incorrect_password()
    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That email is already used by another account",
        )
    await db.commit()
    return user


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_current_user_password(
    data: PasswordChange, current_user: CurrentUser, db: DBSession
) -> None:
    """The current user changes its own password, confirming the current one."""
    try:
        await UserService(db).change_password(current_user, data)
    except IncorrectPassword:
        raise _incorrect_password()
    await db.commit()
