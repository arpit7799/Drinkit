"""Multi-channel customer notification audit log persistence model."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import BaseModel


class NotificationLog(BaseModel):
    """Persisted push, SMS, WhatsApp, or email notification dispatched to a customer."""

    __tablename__ = "notification_logs"
    __table_args__ = (
        CheckConstraint(
            "channel IN ('push', 'sms', 'whatsapp', 'email')",
            name="channel_valid",
        ),
        CheckConstraint(
            "status IN ('queued', 'sent', 'failed')",
            name="status_valid",
        ),
        Index("ix_notification_logs_user", "user_id", "created_at"),
        Index("ix_notification_logs_order", "order_id"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    order_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
    )
    channel: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'push'"))
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'sent'"))
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
