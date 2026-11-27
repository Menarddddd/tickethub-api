import secrets
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum as PyEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.event import Base


class TicketStatus(str, PyEnum):
    RESERVED = "reserved"  # Temporarily held before payment
    PURCHASED = "purchased"  # Paid and valid for entry
    CHECKED_IN = "checked_in"  # Scanned at the venue
    CANCELLED = "cancelled"  # Voided or refunded
    EXPIRED = "expired"  # Hold timed out before payment


def generate_ticket_code() -> str:
    # Produces a short, URL-safe unique code like "TKT-9F3A81C2D4"
    return f"TKT-{secrets.token_hex(5).upper()}"


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    buyer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Unique code used for QR generation & door check-in
    ticket_code: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        default=generate_ticket_code,
        nullable=False,
        index=True,
    )

    # Snapshot of price at the time of reservation/purchase
    price_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, name="ticket_status"),
        default=TicketStatus.RESERVED,
        nullable=False,
        index=True,
    )

    # Hold & lifecycle timestamps
    reserved_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    purchased_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    checked_in_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships (uncomment once User and Event relationships are wired up)
    # event: Mapped["Event"] = relationship(back_populates="tickets")
    # buyer: Mapped["User"] = relationship(back_populates="tickets")

    __table_args__ = (
        CheckConstraint("price_paid >= 0", name="ck_ticket_price_non_negative"),
    )
