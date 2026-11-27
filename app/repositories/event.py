from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event


async def get_by_id(id: int, db: AsyncSession) -> Event | None:
    stmt = select(Event).where(Event.id == id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_all(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    organizer_id: int | None = None,
) -> tuple[list[Event], int]:
    base_stmt = select(Event)
    count_stmt = select(func.count()).select_from(Event)

    if organizer_id is not None:
        base_stmt = base_stmt.where(Event.organizer_id == organizer_id)
        count_stmt = count_stmt.where(Event.organizer_id == organizer_id)

    total = await db.scalar(count_stmt) or 0

    stmt = (
        base_stmt.order_by(Event.created_at.desc(), Event.id.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    items = list(result.scalars().all())
    return items, total


async def create_event(event: Event, db: AsyncSession) -> Event:
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def update_event(event: Event, db: AsyncSession) -> Event:
    """
    Takes updated event, applies changes in DB, and returns the refreshed event.
    """
    await db.commit()
    await db.refresh(event)
    return event


async def delete_event(event: Event, db: AsyncSession) -> None:
    await db.delete(event)
    await db.commit()
