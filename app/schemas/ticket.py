from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.models.ticket import TicketStatus


class TicketReserveRequest(BaseModel):
    quantity: int = Field(
        default=1, ge=1, le=10, description="Number of tickets to reserve"
    )


class TicketResponse(BaseModel):
    id: int
    event_id: int
    buyer_id: int
    ticket_code: str
    price_paid: Decimal
    status: TicketStatus
    reserved_until: datetime | None = None
    purchased_at: datetime | None = None
    checked_in_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    total: int
    limit: int
    offset: int
