import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException
from app.models.event import Event, EventStatus
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User
from app.repositories import event as event_repo
from app.repositories import ticket as ticket_repo

logger = logging.getLogger(__name__)

RESERVATION_HOLD_MINUTES = 1


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _ensure_not_deleted(user: User) -> None:
    if getattr(user, "deleted_at", None):
        logger.warning("Action blocked for deactivated account: user_id=%s", user.id)
        raise BadRequestException("Account is deactivated")


def _ensure_admin(user: User) -> None:
    _ensure_not_deleted(user)
    if user.role != "admin":
        logger.warning(
            "Blocked non-admin from admin action: user_id=%s role=%r",
            user.id,
            user.role,
        )
        raise BadRequestException("Admin privileges required")


def _ensure_can_view_or_manage_ticket(
    ticket: Ticket,
    event: Event,
    user: User,
) -> None:
    _ensure_not_deleted(user)
    is_buyer = ticket.buyer_id == user.id
    is_event_owner = user.role == "organizer" and event.organizer_id == user.id
    is_admin = user.role == "admin"

    if not (is_buyer or is_event_owner or is_admin):
        logger.warning(
            "Blocked unauthorized ticket access: user_id=%s ticket_id=%s buyer_id=%s",
            user.id,
            ticket.id,
            ticket.buyer_id,
        )
        raise BadRequestException("You are not authorized to access this ticket")


def _ensure_can_manage_event_tickets(event: Event, user: User) -> None:
    _ensure_not_deleted(user)
    if user.role == "admin":
        return
    if user.role == "organizer" and event.organizer_id == user.id:
        return
    logger.warning(
        "Blocked unauthorized event ticket listing: user_id=%s event_id=%s",
        user.id,
        event.id,
    )
    raise BadRequestException("You do not manage this event")


async def _get_event_or_raise(event_id: int, db: AsyncSession) -> Event:
    event = await event_repo.get_by_id(event_id, db)
    if not event:
        logger.warning("Event not found for ticket operation: event_id=%s", event_id)
        raise BadRequestException("Event not found")
    return event


async def _get_ticket_or_raise(ticket_id: int, db: AsyncSession) -> Ticket:
    ticket = await ticket_repo.get_by_id(ticket_id, db)
    if not ticket:
        logger.warning("Ticket not found: ticket_id=%s", ticket_id)
        raise BadRequestException("Ticket not found")
    return ticket


async def _expire_if_needed(ticket: Ticket, event: Event, db: AsyncSession) -> None:
    now = datetime.now(timezone.utc)
    if (
        ticket.status == TicketStatus.RESERVED
        and ticket.reserved_until is not None
        and _as_utc(ticket.reserved_until) <= now
    ):
        ticket.status = TicketStatus.EXPIRED
        ticket.reserved_until = None
        event.available_tickets += 1
        await ticket_repo.update_ticket(ticket, db)
        await event_repo.update_event(event, db)
        logger.info(
            "Expired reserved ticket and restored availability: ticket_id=%s event_id=%s",
            ticket.id,
            event.id,
        )


async def get_ticket_service(
    ticket_id: int,
    db: AsyncSession,
    current_user: User,
) -> Ticket:
    ticket = await _get_ticket_or_raise(ticket_id, db)
    event = await _get_event_or_raise(ticket.event_id, db)
    _ensure_can_view_or_manage_ticket(ticket, event, current_user)
    await _expire_if_needed(ticket, event, db)
    return ticket


async def list_my_tickets_service(
    db: AsyncSession,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    status: TicketStatus | None = None,
) -> tuple[list[Ticket], int]:
    _ensure_not_deleted(current_user)
    return await ticket_repo.list_by_buyer(
        buyer_id=current_user.id,
        skip=skip,
        limit=limit,
        status=status,
        db=db,
    )


async def list_event_tickets_service(
    event_id: int,
    db: AsyncSession,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    status: TicketStatus | None = None,
) -> tuple[list[Ticket], int]:
    event = await _get_event_or_raise(event_id, db)
    _ensure_can_manage_event_tickets(event, current_user)
    return await ticket_repo.list_by_event(
        event_id=event_id,
        skip=skip,
        limit=limit,
        status=status,
        db=db,
    )


async def reserve_ticket_service(
    event_id: int,
    db: AsyncSession,
    current_user: User,
) -> Ticket:
    _ensure_not_deleted(current_user)
    event = await _get_event_or_raise(event_id, db)

    if event.status != EventStatus.PUBLISHED:
        raise BadRequestException("Tickets can only be reserved for published events")

    if event.available_tickets <= 0:
        raise BadRequestException("No tickets available for this event")

    now = datetime.now(timezone.utc)
    event.available_tickets -= 1
    await event_repo.update_event(event, db)

    new_ticket = Ticket(
        event_id=event.id,
        buyer_id=current_user.id,
        price_paid=event.ticket_price,
        status=TicketStatus.RESERVED,
        reserved_until=now + timedelta(minutes=RESERVATION_HOLD_MINUTES),
    )
    created_ticket = await ticket_repo.create_ticket(new_ticket, db)
    logger.info(
        "Ticket reserved: ticket_id=%s event_id=%s buyer_id=%s",
        created_ticket.id,
        event.id,
        current_user.id,
    )
    return created_ticket


async def purchase_ticket_service(
    ticket_id: int,
    db: AsyncSession,
    current_user: User,
) -> Ticket:
    _ensure_not_deleted(current_user)
    ticket = await _get_ticket_or_raise(ticket_id, db)
    event = await _get_event_or_raise(ticket.event_id, db)

    if ticket.buyer_id != current_user.id and current_user.role != "admin":
        raise BadRequestException("You do not own this ticket")

    await _expire_if_needed(ticket, event, db)

    if ticket.status != TicketStatus.RESERVED:
        raise BadRequestException(
            f"Cannot purchase ticket in {ticket.status.value} state"
        )

    now = datetime.now(timezone.utc)
    ticket.status = TicketStatus.PURCHASED
    ticket.purchased_at = now
    ticket.reserved_until = None

    updated_ticket = await ticket_repo.update_ticket(ticket, db)
    logger.info(
        "Ticket purchased: ticket_id=%s by user_id=%s",
        updated_ticket.id,
        current_user.id,
    )
    return updated_ticket


async def cancel_ticket_service(
    ticket_id: int,
    db: AsyncSession,
    current_user: User,
) -> Ticket:
    ticket = await _get_ticket_or_raise(ticket_id, db)
    event = await _get_event_or_raise(ticket.event_id, db)
    _ensure_can_view_or_manage_ticket(ticket, event, current_user)

    if ticket.status in (
        TicketStatus.CANCELLED,
        TicketStatus.EXPIRED,
        TicketStatus.CHECKED_IN,
    ):
        raise BadRequestException(
            f"Cannot cancel ticket in {ticket.status.value} state"
        )

    was_active_or_reserved = ticket.status in (
        TicketStatus.RESERVED,
        TicketStatus.PURCHASED,
    )
    ticket.status = TicketStatus.CANCELLED
    ticket.reserved_until = None

    if was_active_or_reserved:
        event.available_tickets += 1
        await event_repo.update_event(event, db)

    updated_ticket = await ticket_repo.update_ticket(ticket, db)
    logger.info(
        "Ticket cancelled: ticket_id=%s by user_id=%s",
        updated_ticket.id,
        current_user.id,
    )
    return updated_ticket


async def check_in_ticket_service(
    ticket_id: int,
    db: AsyncSession,
    current_user: User,
) -> Ticket:
    ticket = await _get_ticket_or_raise(ticket_id, db)
    event = await _get_event_or_raise(ticket.event_id, db)
    _ensure_can_manage_event_tickets(event, current_user)

    if ticket.status != TicketStatus.PURCHASED:
        raise BadRequestException(
            f"Only purchased tickets can be checked in (current: {ticket.status.value})"
        )

    ticket.status = TicketStatus.CHECKED_IN
    ticket.checked_in_at = datetime.now(timezone.utc)

    updated_ticket = await ticket_repo.update_ticket(ticket, db)
    logger.info(
        "Ticket checked in: ticket_id=%s by user_id=%s",
        updated_ticket.id,
        current_user.id,
    )
    return updated_ticket


async def expire_reservations_service(
    db: AsyncSession,
    current_user: User,
) -> int:
    _ensure_admin(current_user)
    now = datetime.now(timezone.utc)
    expired_tickets = await ticket_repo.list_expired_reservations(now, db)

    count = 0
    for ticket in expired_tickets:
        event = await _get_event_or_raise(ticket.event_id, db)
        ticket.status = TicketStatus.EXPIRED
        ticket.reserved_until = None
        event.available_tickets += 1
        await ticket_repo.update_ticket(ticket, db)
        await event_repo.update_event(event, db)
        count += 1

    logger.info(
        "Expired %d reservations by admin_id=%s",
        count,
        current_user.id,
    )
    return count
