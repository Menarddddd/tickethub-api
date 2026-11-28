from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket, TicketStatus


async def get_by_id(id: int, db: AsyncSession) -> Ticket | None:
    stmt = select(Ticket).where(Ticket.id == id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_by_code(ticket_code: str, db: AsyncSession) -> Ticket | None:
    stmt = select(Ticket).where(Ticket.ticket_code == ticket_code)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def list_by_buyer(
    buyer_id: int,
    skip: int = 0,
    limit: int = 20,
    status: TicketStatus | None = None,
    *,
    db: AsyncSession,
) -> tuple[list[Ticket], int]:
    base_stmt = select(Ticket).where(Ticket.buyer_id == buyer_id)
    count_stmt = (
        select(func.count()).select_from(Ticket).where(Ticket.buyer_id == buyer_id)
    )

    if status is not None:
        base_stmt = base_stmt.where(Ticket.status == status)
        count_stmt = count_stmt.where(Ticket.status == status)

    total = await db.scalar(count_stmt) or 0

    stmt = (
        base_stmt.order_by(Ticket.created_at.desc(), Ticket.id.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    items = list(result.scalars().all())
    return items, total


async def list_by_event(
    event_id: int,
    skip: int = 0,
    limit: int = 20,
    status: TicketStatus | None = None,
    *,
    db: AsyncSession,
) -> tuple[list[Ticket], int]:
    base_stmt = select(Ticket).where(Ticket.event_id == event_id)
    count_stmt = (
        select(func.count()).select_from(Ticket).where(Ticket.event_id == event_id)
    )

    if status is not None:
        base_stmt = base_stmt.where(Ticket.status == status)
        count_stmt = count_stmt.where(Ticket.status == status)

    total = await db.scalar(count_stmt) or 0

    stmt = (
        base_stmt.order_by(Ticket.created_at.desc(), Ticket.id.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    items = list(result.scalars().all())
    return items, total


async def list_expired_reservations(
    now: datetime,
    db: AsyncSession,
) -> list[Ticket]:
    stmt = (
        select(Ticket)
        .where(
            Ticket.status == TicketStatus.RESERVED,
            Ticket.reserved_until.is_not(None),
            Ticket.reserved_until <= now,
        )
        .order_by(Ticket.created_at.asc(), Ticket.id.asc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_ticket(ticket: Ticket, db: AsyncSession) -> Ticket:
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return ticket


async def update_ticket(ticket: Ticket, db: AsyncSession) -> Ticket:
    """
    Takes updated ticket, applies changes in DB, and returns the refreshed ticket.
    """
    await db.commit()
    await db.refresh(ticket)
    return ticket


async def delete_ticket(ticket: Ticket, db: AsyncSession) -> None:
    await db.delete(ticket)
    await db.commit()
