from datetime import datetime, timezone
import sqlalchemy as sa
from enum import Enum as PyEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class EventStatus(str, PyEnum):
    PUBLISHED = "published"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    organizer_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    venue: Mapped[str] = mapped_column(sa.String(255), nullable=False)

    starts_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, index=True
    )
    ends_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False
    )

    ticket_price: Mapped[float] = mapped_column(
        sa.Numeric(10, 2), nullable=False, default=0.00
    )
    total_tickets: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    available_tickets: Mapped[int] = mapped_column(sa.Integer, nullable=False)

    status: Mapped[EventStatus] = mapped_column(
        sa.Enum(EventStatus, name="event_status"),
        default=EventStatus.PUBLISHED,
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships (uncomment once User and Ticket models exist)
    # organizer: Mapped["User"] = relationship(back_populates="events")
    # tickets: Mapped[list["Ticket"]] = relationship(back_populates="event")

    __table_args__ = (
        sa.CheckConstraint("total_tickets > 0", name="ck_event_total_tickets_positive"),
        sa.CheckConstraint(
            "available_tickets >= 0", name="ck_event_available_tickets_non_negative"
        ),
        sa.CheckConstraint(
            "available_tickets <= total_tickets", name="ck_event_available_lte_total"
        ),
        sa.CheckConstraint("ends_at > starts_at", name="ck_event_end_after_start"),
    )
