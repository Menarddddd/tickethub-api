from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import user as user_repo
from app.schemas.user import UserCreate
from app.models.user import User


async def login_service(
    username: str,
    password: str,
    db: AsyncSession,
):
    user = await user_repo.get_by_username(username.strip().lower(), db)
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username or password is incorrect.",
        )

    if user.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is deactivated, recover it first",
        )

    access_token = create_access_token({"sub": str(user.id)})

    return {"access_token": access_token}


async def signup_service(form_data: UserCreate, db: AsyncSession) -> User:
    user = await user_repo.get_by_username(form_data.username, db)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid username.",
        )

    user = await user_repo.get_by_email(form_data.email, db)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email.",
        )

    new_user = User(
        email=form_data.email,
        username=form_data.username,
        first_name=form_data.first_name,
        last_name=form_data.last_name,
        hashed_password=hash_password(form_data.password),
        role="user",
    )

    return await user_repo.create_user(new_user, db)
