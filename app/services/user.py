import logging
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import user as user_repo
from app.schemas.user import ChangePassword, UserCreate, UserDelete, UserUpdate
from app.models.user import User
from app.core.exceptions import CredentialsException, BadRequestException

logger = logging.getLogger(__name__)


async def login_service(
    username: str,
    password: str,
    db: AsyncSession,
):
    normalized_username = username.strip().lower()
    user = await user_repo.get_by_username(normalized_username, db)
    if not user or not verify_password(password, user.hashed_password):
        logger.warning(
            "Failed login attempt for username=%r, user_exists=%s",
            normalized_username,
            bool(user),
        )
        raise CredentialsException()

    if user.deleted_at:
        logger.warning(
            "Failed login attempt for marked to be deleted user: username=%s",
            normalized_username,
        )
        raise BadRequestException("User account is deactivated, recover it first")

    access_token = create_access_token({"sub": str(user.id)})
    logger.info("Successful login for user_id=%s", user.id)
    return {"access_token": access_token}


async def signup_service(form_data: UserCreate, db: AsyncSession) -> User:
    if await user_repo.get_by_username(form_data.username, db):
        logger.warning(
            "Failed user creation: existing username, username=%r",
            form_data.username,
        )
        raise BadRequestException("Invalid username")

    if await user_repo.get_by_email(form_data.email, db):
        logger.warning(
            "Failed user creation: invalid or existing email, email=%r",
            form_data.email,
        )
        raise BadRequestException("Invalid email")

    new_user = User(
        email=form_data.email,
        username=form_data.username,
        first_name=form_data.first_name,
        last_name=form_data.last_name,
        hashed_password=hash_password(form_data.password),
        role="user",
    )

    created_user = await user_repo.create_user(new_user, db)
    logger.info("User created successfully: user_id=%s", created_user.id)
    return created_user


async def change_password_service(
    form_data: ChangePassword, db: AsyncSession, current_user: User
) -> None:
    if not verify_password(form_data.current_password, current_user.hashed_password):
        logger.warning(
            "Failed password change: incorrect password for user_id=%s",
            current_user.id,
        )
        raise CredentialsException("Incorrect password")

    current_user.hashed_password = hash_password(form_data.new_password)
    await user_repo.update_user(current_user, db)
    logger.info("Password changed successfully for user_id=%s", current_user.id)


async def update_user_service(
    form_data: UserUpdate, db: AsyncSession, current_user: User
) -> User:
    user_data = form_data.model_dump(exclude_unset=True)

    if not user_data:
        logger.warning(
            "Failed user update, no field set for user_id=%s",
            current_user.id,
        )
        raise BadRequestException("No fields provided to update")

    if "email" in user_data and user_data["email"] is not None:
        existing_email_user = await user_repo.get_by_email(user_data["email"], db)
        if existing_email_user and existing_email_user.id != current_user.id:
            logger.info(
                "Failed email update for user_id=%s: email=%r unavailable",
                current_user.id,
                user_data["email"],
            )
            raise BadRequestException("Email is not valid or available")

    if "username" in user_data and user_data["username"] is not None:
        existing_username_user = await user_repo.get_by_username(
            user_data["username"], db
        )
        if existing_username_user and existing_username_user.id != current_user.id:
            logger.info(
                "Failed username update for user_id=%s: username=%r unavailable",
                current_user.id,
                user_data["username"],
            )
            raise BadRequestException("Username is not valid or available")

    for key, val in user_data.items():
        setattr(current_user, key, val)

    updated_user = await user_repo.update_user(current_user, db)
    logger.info("Updated user successfully for user_id=%s", updated_user.id)
    return updated_user


async def delete_user(
    form_data: UserDelete, db: AsyncSession, current_user: User
) -> None:
    if not verify_password(
        form_data.password,
        current_user.hashed_password,
    ):
        logger.warning(
            "Failed delete user: incorrect password for user_id=%s",
            current_user.id,
        )
        raise CredentialsException("Incorrect password")

    current_user.deleted_at = datetime.now(timezone.utc)
    await user_repo.update_user(current_user, db)
    logger.info("User marked to be deleted in 15 days for user_id=%s", current_user.id)
