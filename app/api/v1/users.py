from app.core.database import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services import user as user_service
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import get_current_user

router = APIRouter()


@router.post("/login", status_code=status.HTTP_200_OK)
async def login(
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
async def me(user: Annotated[User, Depends(get_current_user)]):
    return user
