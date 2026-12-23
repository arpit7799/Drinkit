"""Post-order support, 1-tap instant refund, and order/rider rating service."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.orders import Order, OrderLine
from app.models.outbox_event import OutboxEvent
from app.models.promotions_tax import LoyaltyTransaction, LoyaltyTransactionType
from app.models.support import OrderRating, SupportTicket
from app.modules.promotions.service import get_or_create_loyalty_account

INSTANT_GOODWILL_CAP_MINOR = 15000  # ₹150.00 cap for order-level instant refund


async def report_order_issue(
    session: AsyncSession,
    *,
    customer_id: UUID,
    order_id: UUID,
    order_line_id: UUID | None,
    issue_type: str,
    description: str,
    auto_refund: bool = True,
) -> SupportTicket:
    """Report an issue and optionally trigger Blinkit-style 1-tap instant refund."""
    order = await session.get(Order, order_id)
    if order is None or order.user_id != customer_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    refund_minor = 0
    if order_line_id is not None:
        line = await session.get(OrderLine, order_line_id)
        if line is None or line.order_id != order_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Order line not found"
            )
        refund_minor = line.line_total_minor
    else:
        refund_minor = min(order.total_minor, INSTANT_GOODWILL_CAP_MINOR)

    resolution_status = "open"
    points_credited = 0

    if auto_refund and refund_minor > 0:
        resolution_status = "instant_refunded"
        points_credited = max(1, refund_minor // 100)
        account = await get_or_create_loyalty_account(session, customer_id)
        account.points_balance += points_credited
        account.tier_updated_at = datetime.now(UTC)
        session.add(
            LoyaltyTransaction(
                account_id=account.id,
                transaction_type=LoyaltyTransactionType.ADJUST,
                points_delta=points_credited,
                balance_after=account.points_balance,
                order_id=order_id,
                description=f"Instant refund credit for {issue_type} on order {order_id}",
            )
        )

    ticket = SupportTicket(
        order_id=order_id,
        customer_id=customer_id,
        order_line_id=order_line_id,
        issue_type=issue_type,
        description=description.strip(),
        resolution_status=resolution_status,
        refund_amount_minor=refund_minor if resolution_status == "instant_refunded" else 0,
        loyalty_points_credited=points_credited,
    )
    session.add(ticket)
    await session.flush()

    session.add(
        OutboxEvent(
            aggregate_type="support",
            aggregate_id=ticket.id,
            event_type="support.ticket_created",
            payload={
                "ticket_id": str(ticket.id),
                "order_id": str(order_id),
                "customer_id": str(customer_id),
                "resolution_status": resolution_status,
                "refund_amount_minor": ticket.refund_amount_minor,
            },
        )
    )
    await session.flush()
    return ticket


async def list_customer_tickets(session: AsyncSession, customer_id: UUID) -> list[SupportTicket]:
    """List support tickets for an authenticated customer."""
    res = await session.scalars(
        select(SupportTicket)
        .where(SupportTicket.customer_id == customer_id)
        .order_by(desc(SupportTicket.created_at))
    )
    return list(res.all())


async def submit_order_rating_and_tip(
    session: AsyncSession,
    *,
    customer_id: UUID,
    order_id: UUID,
    order_score: int,
    packing_score: int,
    rider_score: int,
    tip_minor: int = 0,
    comment: str | None = None,
) -> OrderRating:
    """Record customer rating for order, packing, and rider along with optional tip."""
    order = await session.get(Order, order_id)
    if order is None or order.user_id != customer_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    delivery = await session.scalar(select(Delivery).where(Delivery.order_id == order_id))
    courier_id = delivery.courier_id if delivery else None

    existing = await session.scalar(select(OrderRating).where(OrderRating.order_id == order_id))
    if existing is not None:
        existing.order_score = order_score
        existing.packing_score = packing_score
        existing.rider_score = rider_score
        existing.tip_minor = tip_minor
        existing.comment = comment
        existing.courier_id = courier_id
        rating = existing
    else:
        rating = OrderRating(
            order_id=order_id,
            customer_id=customer_id,
            courier_id=courier_id,
            order_score=order_score,
            packing_score=packing_score,
            rider_score=rider_score,
            tip_minor=tip_minor,
            comment=comment,
        )
        session.add(rating)

    await session.flush()

    session.add(
        OutboxEvent(
            aggregate_type="order",
            aggregate_id=order_id,
            event_type="order.rated",
            payload={
                "order_id": str(order_id),
                "customer_id": str(customer_id),
                "courier_id": str(courier_id) if courier_id else None,
                "order_score": order_score,
                "tip_minor": tip_minor,
            },
        )
    )
    await session.flush()
    return rating
