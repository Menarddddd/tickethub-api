from app.core.database import get_db
from app.schemas.user import (
    ChangePassword,
    Token,
    UserCreate,
    UserDelete,
    UserResponse,
    UserUpdate,
)
from app.services import user as user_service
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import get_current_user
from app.core.limiter import limiter

router = APIRouter()


@router.post("/login", response_model=Token, status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def login(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await user_service.login_service(
        form_data.username,
        form_data.password,
        db,
    )


@router.post(
    "/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def signup(
    form_data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await user_service.signup_service(
        form_data,
        db,
    )


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def change_password(
    form_data: ChangePassword,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    await user_service.change_password_service(form_data, db, current_user)


@router.post(
    "/update-user",
    status_code=status.HTTP_200_OK,
)
async def update_user(
    form_data: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await user_service.update_user_service(form_data, db, current_user)


@router.post(
    "/delete-user",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user(
    form_data: UserDelete,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    await user_service.delete_user(form_data, db, current_user)
