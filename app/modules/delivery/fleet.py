"""Real-time rider fleet GPS tracking and nearest-courier auto-dispatch."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Courier, Delivery
from app.models.orders import Order
from app.models.outbox_event import OutboxEvent


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance in kilometers between two GPS points."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def create_courier(
    session: AsyncSession,
    *,
    name: str,
    phone: str,
    vehicle_type: str,
    lat: float | None = None,
    lng: float | None = None,
) -> Courier:
    """Register a new delivery partner in the fleet."""
    courier = Courier(
        name=name.strip(),
        phone=phone.strip(),
        vehicle_type=vehicle_type,
        is_active=True,
        current_lat=lat,
        current_lng=lng,
    )
    session.add(courier)
    await session.flush()
    return courier


async def list_couriers(session: AsyncSession) -> list[Courier]:
    """List all registered couriers ordered by active status and name."""
    res = await session.scalars(select(Courier).order_by(Courier.is_active.desc(), Courier.name))
    return list(res.all())


async def update_courier_location(
    session: AsyncSession,
    *,
    courier_id: UUID,
    lat: float,
    lng: float,
    is_active: bool | None = None,
) -> Courier:
    """Ingest live GPS coordinates from a rider app."""
    courier = await session.get(Courier, courier_id)
    if courier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Courier not found")
    courier.current_lat = lat
    courier.current_lng = lng
    if is_active is not None:
        courier.is_active = is_active
    await session.flush()
    return courier


async def auto_dispatch_nearest_courier(
    session: AsyncSession,
    *,
    order_id: UUID,
    target_lat: float,
    target_lng: float,
) -> Delivery:
    """Assign the nearest idle active courier to an order and emit an outbox event."""
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    couriers_res = await session.scalars(select(Courier).where(Courier.is_active.is_(True)))
    active_couriers = list(couriers_res.all())
    if not active_couriers:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No active couriers available for dispatch",
        )

    busy_ids_res = await session.scalars(
        select(Delivery.courier_id).where(
            Delivery.courier_id.is_not(None),
            Delivery.status.in_(["assigned", "picked_up", "in_transit"]),
        )
    )
    busy_ids = {cid for cid in busy_ids_res.all() if cid is not None}
    candidates = [c for c in active_couriers if c.id not in busy_ids] or active_couriers

    def _distance_key(c: Courier) -> tuple[int, float]:
        if c.current_lat is None or c.current_lng is None:
            return (1, float("inf"))
        return (0, haversine_km(c.current_lat, c.current_lng, target_lat, target_lng))

    chosen = min(candidates, key=_distance_key)
    now = datetime.now(UTC)

    delivery = await session.scalar(select(Delivery).where(Delivery.order_id == order_id))
    if delivery is None:
        delivery = Delivery(
            order_id=order_id,
            courier_id=chosen.id,
            status="assigned",
            tracking_number=f"DRK-{order_id.hex[:8].upper()}",
            tracking_url=f"/track/{order_id}",
            estimated_delivery_at=now + timedelta(minutes=10),
        )
        session.add(delivery)
    else:
        delivery.courier_id = chosen.id
        delivery.status = "assigned"
        delivery.estimated_delivery_at = now + timedelta(minutes=10)
        if not delivery.tracking_number:
            delivery.tracking_number = f"DRK-{order_id.hex[:8].upper()}"

    session.add(
        OutboxEvent(
            aggregate_type="delivery",
            aggregate_id=order_id,
            event_type="delivery.rider_assigned",
            payload={
                "order_id": str(order_id),
                "courier_id": str(chosen.id),
                "courier_name": chosen.name,
                "vehicle_type": chosen.vehicle_type,
                "tracking_number": delivery.tracking_number,
            },
        )
    )
    await session.flush()
    return delivery


async def advance_delivery_status(
    session: AsyncSession,
    *,
    order_id: UUID,
    new_status: str,
) -> Delivery:
    """Transition delivery status along the Blinkit fulfillment lifecycle."""
    allowed = {"picked_up", "in_transit", "delivered", "failed", "cancelled"}
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported delivery status '{new_status}'",
        )

    delivery = await session.scalar(select(Delivery).where(Delivery.order_id == order_id))
    if delivery is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found")

    delivery.status = new_status
    if new_status == "delivered":
        delivery.actual_delivery_at = datetime.now(UTC)

    session.add(
        OutboxEvent(
            aggregate_type="delivery",
            aggregate_id=order_id,
            event_type=f"delivery.{new_status}",
            payload={
                "order_id": str(order_id),
                "courier_id": str(delivery.courier_id) if delivery.courier_id else None,
                "status": new_status,
            },
        )
    )
    await session.flush()
    return delivery


async def get_delivery_by_order(session: AsyncSession, order_id: UUID) -> Delivery | None:
    """Fetch delivery and assigned courier for an order."""
    return await session.scalar(select(Delivery).where(Delivery.order_id == order_id))
