from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.ticket import TicketStatus
from app.models.user import User
from app.schemas.ticket import TicketListResponse, TicketResponse
from app.services import ticket as ticket_service

router = APIRouter()


@router.get(
    "/me",
    response_model=TicketListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_my_tickets(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ticket_status: TicketStatus | None = None,
):
    items, total = await ticket_service.list_my_tickets_service(
        db=db,
        current_user=current_user,
        skip=skip,
        limit=limit,
        status=ticket_status,
    )
    return TicketListResponse(
        items=[TicketResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=skip,
    )


@router.get(
    "/events/{event_id}",
    response_model=TicketListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_event_tickets(
    event_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ticket_status: TicketStatus | None = None,
):
    items, total = await ticket_service.list_event_tickets_service(
        event_id=event_id,
        db=db,
        current_user=current_user,
        skip=skip,
        limit=limit,
        status=ticket_status,
    )
    return TicketListResponse(
        items=[TicketResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=skip,
    )


@router.get(
    "/{ticket_id}",
    response_model=TicketResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ticket(
    ticket_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await ticket_service.get_ticket_service(ticket_id, db, current_user)


@router.post(
    "/reserve/{event_id}",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
async def reserve_ticket(
    event_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await ticket_service.reserve_ticket_service(event_id, db, current_user)


@router.post(
    "/{ticket_id}/purchase",
    response_model=TicketResponse,
    status_code=status.HTTP_200_OK,
)
async def purchase_ticket(
    ticket_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await ticket_service.purchase_ticket_service(ticket_id, db, current_user)


@router.post(
    "/{ticket_id}/cancel",
    response_model=TicketResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_ticket(
    ticket_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await ticket_service.cancel_ticket_service(ticket_id, db, current_user)


@router.post(
    "/{ticket_id}/check-in",
    response_model=TicketResponse,
    status_code=status.HTTP_200_OK,
)
async def check_in_ticket(
    ticket_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await ticket_service.check_in_ticket_service(ticket_id, db, current_user)


@router.post(
    "/expire-reservations",
    status_code=status.HTTP_200_OK,
)
async def expire_reservations(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    expired_count = await ticket_service.expire_reservations_service(db, current_user)
    return {"expired_count": expired_count}
