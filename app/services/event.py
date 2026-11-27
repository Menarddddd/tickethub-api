import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException
from app.models.event import Event, EventStatus
from app.models.user import User
from app.repositories import event as event_repo
from app.schemas.event import EventCreate, EventUpdate

logger = logging.getLogger(__name__)

ADMIN_ONLY_STATUSES = {EventStatus.CANCELLED, EventStatus.COMPLETED}


def _ensure_not_deleted(user: User) -> None:
    if getattr(user, "deleted_at", None):
        logger.warning("Action blocked for deactivated account: user_id=%s", user.id)
        raise BadRequestException("Account is deactivated")


def _ensure_organizer_or_admin(user: User) -> None:
    _ensure_not_deleted(user)
    if user.role not in ("organizer", "admin"):
        logger.warning(
            "Blocked regular user from organizer action: user_id=%s role=%r",
            user.id,
            user.role,
        )
        raise BadRequestException("Organizer or admin privileges required")


def _ensure_admin(user: User) -> None:
    _ensure_not_deleted(user)
    if user.role != "admin":
        logger.warning(
            "Blocked non-admin from admin action: user_id=%s role=%r",
            user.id,
            user.role,
        )
        raise BadRequestException("Admin privileges required")


def _ensure_can_manage_event(event: Event, user: User) -> None:
    _ensure_organizer_or_admin(user)
    if user.role == "organizer" and event.organizer_id != user.id:
        logger.warning(
            "Blocked organizer from modifying another organizer's event: user_id=%s event_id=%s owner_id=%s",
            user.id,
            event.id,
            event.organizer_id,
        )
        raise BadRequestException("You do not own this event")


def _ensure_status_allowed(target_status: EventStatus | None, user: User) -> None:
    if (
        target_status is not None
        and target_status in ADMIN_ONLY_STATUSES
        and user.role != "admin"
    ):
        logger.warning(
            "Blocked non-admin from setting status=%r: user_id=%s role=%r",
            target_status,
            user.id,
            user.role,
        )
        raise BadRequestException(f"Only admin can set status to {target_status.value}")


async def get_event_service(event_id: int, db: AsyncSession) -> Event:
    event = await event_repo.get_by_id(event_id, db)
    if not event:
        logger.warning("Event not found: event_id=%s", event_id)
        raise BadRequestException("Event not found")
    return event


async def list_events_service(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    organizer_id: int | None = None,
) -> tuple[list[Event], int]:
    return await event_repo.get_all(
        db=db,
        skip=skip,
        limit=limit,
        organizer_id=organizer_id,
    )


async def create_event_service(
    form_data: EventCreate,
    db: AsyncSession,
    current_user: User,
) -> Event:
    _ensure_organizer_or_admin(current_user)
    _ensure_status_allowed(form_data.status, current_user)

    if form_data.ends_at <= form_data.starts_at:
        logger.warning(
            "Failed event creation for user_id=%s: ends_at before or equal to starts_at",
            current_user.id,
        )
        raise BadRequestException("Event end time must be after start time")

    new_event = Event(
        organizer_id=current_user.id,
        title=form_data.title.strip(),
        description=form_data.description,
        venue=form_data.venue.strip(),
        starts_at=form_data.starts_at,
        ends_at=form_data.ends_at,
        ticket_price=form_data.ticket_price,
        total_tickets=form_data.total_tickets,
        available_tickets=form_data.total_tickets,
        status=form_data.status,
    )

    created_event = await event_repo.create_event(new_event, db)
    logger.info(
        "Event created successfully: event_id=%s by user_id=%s (role=%s)",
        created_event.id,
        current_user.id,
        current_user.role,
    )
    return created_event


async def update_event_service(
    event_id: int,
    form_data: EventUpdate,
    db: AsyncSession,
    current_user: User,
) -> Event:
    event = await get_event_service(event_id, db)
    _ensure_can_manage_event(event, current_user)

    event_data = form_data.model_dump(exclude_unset=True)
    if not event_data:
        logger.warning(
            "Failed event update, no fields set for event_id=%s by user_id=%s",
            event_id,
            current_user.id,
        )
        raise BadRequestException("No fields provided to update")

    _ensure_status_allowed(event_data.get("status"), current_user)

    new_start = event_data.get("starts_at", event.starts_at)
    new_end = event_data.get("ends_at", event.ends_at)
    if new_end <= new_start:
        raise BadRequestException("Event end time must be after start time")

    for key, val in event_data.items():
        setattr(event, key, val)

    updated_event = await event_repo.update_event(event, db)
    logger.info(
        "Event updated successfully: event_id=%s by user_id=%s (role=%s)",
        updated_event.id,
        current_user.id,
        current_user.role,
    )
    return updated_event


async def delete_event_service(
    event_id: int,
    db: AsyncSession,
    current_user: User,
) -> None:
    event = await get_event_service(event_id, db)
    _ensure_can_manage_event(event, current_user)

    await event_repo.delete_event(event, db)
    logger.info(
        "Event deleted successfully: event_id=%s by user_id=%s (role=%s)",
        event_id,
        current_user.id,
        current_user.role,
    )


async def force_event_status_service(
    event_id: int,
    status: EventStatus,
    db: AsyncSession,
    current_user: User,
) -> Event:
    """Admin-only action to moderate or change any event's status."""
    _ensure_admin(current_user)
    event = await get_event_service(event_id, db)

    event.status = status
    updated_event = await event_repo.update_event(event, db)
    logger.info(
        "Admin status change: event_id=%s status=%r by admin_id=%s",
        event_id,
        status,
        current_user.id,
    )
    return updated_event
