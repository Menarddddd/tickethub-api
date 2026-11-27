from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.event import EventStatus


class EventBase(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    venue: str = Field(min_length=2, max_length=255)
    starts_at: datetime
    ends_at: datetime
    ticket_price: Decimal = Field(default=Decimal("0.00"), ge=0, decimal_places=2)

    @model_validator(mode="after")
    def validate_dates(self) -> "EventBase":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class EventCreate(EventBase):
    total_tickets: int = Field(
        ..., gt=0, description="Number of tickets allocated for this event"
    )
    status: EventStatus = EventStatus.PUBLISHED


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    venue: str | None = Field(default=None, min_length=2, max_length=255)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    status: EventStatus | None = None


class EventResponse(EventBase):
    id: int
    organizer_id: int
    total_tickets: int
    available_tickets: int
    status: EventStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    items: list[EventResponse]
    total: int
    limit: int
    offset: int
