from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.event import EventStatus
from app.models.user import User
from app.schemas.event import EventCreate, EventResponse, EventUpdate
from app.services import event as event_service

router = APIRouter()


from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.event import EventListResponse


@router.get("/", response_model=EventListResponse, status_code=status.HTTP_200_OK)
async def list_events(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    organizer_id: int | None = None,
):
    items, total = await event_service.list_events_service(
        db=db,
        skip=offset,
        limit=limit,
        organizer_id=organizer_id,
    )
    return EventListResponse(
        items=[EventResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{event_id}", response_model=EventResponse, status_code=status.HTTP_200_OK)
async def get_event(
    event_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await event_service.get_event_service(event_id, db)


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    form_data: EventCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await event_service.create_event_service(form_data, db, current_user)


@router.patch(
    "/{event_id}", response_model=EventResponse, status_code=status.HTTP_200_OK
)
async def update_event(
    event_id: int,
    form_data: EventUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await event_service.update_event_service(
        event_id, form_data, db, current_user
    )


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    await event_service.delete_event_service(event_id, db, current_user)


@router.patch(
    "/{event_id}/status",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
async def force_event_status(
    event_id: int,
    event_status: EventStatus,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await event_service.force_event_status_service(
        event_id=event_id,
        status=event_status,
        db=db,
        current_user=current_user,
    )
