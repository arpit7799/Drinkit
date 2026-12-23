"""Notification template rendering and outbox-to-notification dispatch service."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import NotificationLog
from app.models.orders import Order
from app.models.outbox_event import OutboxEvent


def render_notification_template(event_type: str, payload: dict) -> tuple[str, str]:
    """Render user-facing push/SMS title and body for an outbox domain event."""
    if event_type == "order.created":
        total_inr = int(payload.get("total_minor", 0)) / 100
        return (
            "Order Confirmed! Packing in progress",
            f"Your Drinkit order (₹{total_inr:.2f}) is being picked at the dark store.",
        )
    if event_type == "delivery.rider_assigned":
        rider = payload.get("courier_name", "Your rider")
        return (
            "Rider Assigned!",
            f"{rider} is heading to the dark store to pick up your order.",
        )
    if event_type == "delivery.in_transit":
        return (
            "Out for Delivery!",
            "Your rider is on the way and arriving in a few minutes.",
        )
    if event_type == "delivery.delivered":
        return (
            "Order Delivered!",
            "Enjoy your Drinkit drop! Rate your experience in the app.",
        )
    if event_type == "support.ticket_created":
        refund_inr = int(payload.get("refund_amount_minor", 0)) / 100
        if payload.get("resolution_status") == "instant_refunded":
            return (
                "Instant Refund Processed",
                f"₹{refund_inr:.2f} equivalent Liver Points credited to your account.",
            )
        return (
            "Support Ticket Received",
            "Our team is reviewing your issue and will update you shortly.",
        )
    return (
        "Drinkit Update",
        f"Order update: {event_type}",
    )


async def dispatch_notification(
    session: AsyncSession,
    *,
    user_id: UUID,
    order_id: UUID | None,
    channel: str,
    event_type: str,
    payload: dict,
) -> NotificationLog:
    """Persist a rendered customer notification log entry."""
    title, body = render_notification_template(event_type, payload)
    entry = NotificationLog(
        user_id=user_id,
        order_id=order_id,
        channel=channel,
        event_type=event_type,
        title=title,
        body=body,
        status="sent",
        metadata_json=payload,
    )
    session.add(entry)
    await session.flush()
    return entry


async def sync_outbox_to_notifications(
    session: AsyncSession,
    *,
    user_id: UUID,
    limit: int = 50,
) -> tuple[int, int]:
    """Consume recent outbox events for a user's orders and create notification logs."""
    user_orders = await session.scalars(select(Order.id).where(Order.user_id == user_id))
    order_ids = set(user_orders.all())

    events_res = await session.scalars(
        select(OutboxEvent)
        .where(
            OutboxEvent.event_type.in_(
                [
                    "order.created",
                    "delivery.rider_assigned",
                    "delivery.in_transit",
                    "delivery.delivered",
                    "support.ticket_created",
                ]
            )
        )
        .order_by(desc(OutboxEvent.created_at))
        .limit(limit)
    )
    events = list(events_res.all())

    existing_res = await session.scalars(
        select(NotificationLog).where(NotificationLog.user_id == user_id)
    )
    existing_keys = {
        (n.event_type, str(n.order_id) if n.order_id else None) for n in existing_res.all()
    }

    created = 0
    for ev in events:
        payload = ev.payload or {}
        ev_order_id_str = payload.get("order_id") or (
            str(ev.aggregate_id) if ev.aggregate_type in ("order", "delivery") else None
        )
        ev_order_uuid = UUID(ev_order_id_str) if ev_order_id_str else None
        ev_customer_id = payload.get("customer_id") or payload.get("user_id")

        belongs_to_user = (ev_customer_id == str(user_id)) or (
            ev_order_uuid is not None and ev_order_uuid in order_ids
        )
        if not belongs_to_user:
            continue

        key = (ev.event_type, str(ev_order_uuid) if ev_order_uuid else None)
        if key in existing_keys:
            continue

        await dispatch_notification(
            session,
            user_id=user_id,
            order_id=ev_order_uuid,
            channel="push",
            event_type=ev.event_type,
            payload=payload,
        )
        existing_keys.add(key)
        created += 1

    return len(events), created


async def list_user_notifications(
    session: AsyncSession, user_id: UUID, limit: int = 30
) -> list[NotificationLog]:
    """List recent notifications for an authenticated user."""
    res = await session.scalars(
        select(NotificationLog)
        .where(NotificationLog.user_id == user_id)
        .order_by(desc(NotificationLog.created_at))
        .limit(limit)
    )
    return list(res.all())
