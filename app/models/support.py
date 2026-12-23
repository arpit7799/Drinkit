"""Post-order support tickets, instant refunds, order ratings, and rider tipping models."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import BaseModel


class SupportTicket(BaseModel):
    """Customer issue report with Blinkit-style 1-tap instant refund resolution."""

    __tablename__ = "support_tickets"
    __table_args__ = (
        CheckConstraint(
            "issue_type IN ('missing_item', 'damaged_item', 'wrong_item', "
            "'spilled_drink', 'late_delivery', 'other')",
            name="issue_type_valid",
        ),
        CheckConstraint(
            "resolution_status IN ('open', 'instant_refunded', "
            "'replacement_dispatched', 'closed')",
            name="resolution_status_valid",
        ),
        CheckConstraint("refund_amount_minor >= 0", name="refund_non_negative"),
        Index("ix_support_tickets_customer", "customer_id"),
        Index("ix_support_tickets_order", "order_id"),
    )

    order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    customer_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    order_line_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("order_lines.id", ondelete="SET NULL"),
        nullable=True,
    )
    issue_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    resolution_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'open'"),
    )
    refund_amount_minor: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        server_default=text("0"),
    )
    loyalty_points_credited: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )


class OrderRating(BaseModel):
    """Customer ratings for order, dark-store packing, rider, and optional tip."""

    __tablename__ = "order_ratings"
    __table_args__ = (
        CheckConstraint("order_score >= 1 AND order_score <= 5", name="order_score_range"),
        CheckConstraint("packing_score >= 1 AND packing_score <= 5", name="packing_score_range"),
        CheckConstraint("rider_score >= 1 AND rider_score <= 5", name="rider_score_range"),
        CheckConstraint("tip_minor >= 0", name="tip_non_negative"),
        UniqueConstraint("order_id", name="uq_order_ratings_order"),
        Index("ix_order_ratings_customer", "customer_id"),
    )

    order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    customer_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    courier_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("couriers.id", ondelete="SET NULL"),
        nullable=True,
    )
    order_score: Mapped[int] = mapped_column(Integer, nullable=False)
    packing_score: Mapped[int] = mapped_column(Integer, nullable=False)
    rider_score: Mapped[int] = mapped_column(Integer, nullable=False)
    tip_minor: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        server_default=text("0"),
    )
    comment: Mapped[str | None] = mapped_column(String(500), nullable=True)
