"""FastAPI routes for rider fleet GPS pings, auto-dispatch, and delivery tracking."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.modules.auth.dependencies import get_current_user
from app.modules.delivery.fleet import (
    advance_delivery_status,
    auto_dispatch_nearest_courier,
    create_courier,
    get_delivery_by_order,
    list_couriers,
    update_courier_location,
)
from app.modules.delivery.schemas import CourierCreateRequest, CourierResponse, DeliveryResponse

router = APIRouter(prefix="/delivery", tags=["delivery"])


class CourierPingRequest(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    is_active: bool | None = None


class AutoDispatchRequest(BaseModel):
    target_lat: float = Field(ge=-90.0, le=90.0)
    target_lng: float = Field(ge=-180.0, le=180.0)


class DeliveryStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(picked_up|in_transit|delivered|failed|cancelled)$")


def _courier_resp(c: object) -> CourierResponse:
    return CourierResponse.model_validate(c, from_attributes=True)


def _delivery_resp(d: object) -> DeliveryResponse:
    return DeliveryResponse.model_validate(d, from_attributes=True)


@router.post("/couriers", response_model=CourierResponse, status_code=status.HTTP_201_CREATED)
async def create_courier_endpoint(
    payload: CourierCreateRequest,
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> CourierResponse:
    """Register a new delivery partner."""
    courier = await create_courier(
        session,
        name=payload.name,
        phone=payload.phone,
        vehicle_type=payload.vehicle_type,
    )
    await session.commit()
    await session.refresh(courier)
    return _courier_resp(courier)


@router.get("/couriers", response_model=list[CourierResponse])
async def list_couriers_endpoint(
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[CourierResponse]:
    """List fleet couriers and their latest GPS coordinates."""
    return [_courier_resp(c) for c in await list_couriers(session)]


@router.post("/couriers/{courier_id}/ping", response_model=CourierResponse)
async def courier_ping_endpoint(
    courier_id: UUID,
    payload: CourierPingRequest,
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> CourierResponse:
    """Ingest live GPS coordinates from a rider."""
    courier = await update_courier_location(
        session,
        courier_id=courier_id,
        lat=payload.lat,
        lng=payload.lng,
        is_active=payload.is_active,
    )
    await session.commit()
    await session.refresh(courier)
    return _courier_resp(courier)


@router.post("/orders/{order_id}/auto-dispatch", response_model=DeliveryResponse)
async def auto_dispatch_endpoint(
    order_id: UUID,
    payload: AutoDispatchRequest,
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> DeliveryResponse:
    """Automatically assign the nearest idle active courier to an order."""
    delivery = await auto_dispatch_nearest_courier(
        session,
        order_id=order_id,
        target_lat=payload.target_lat,
        target_lng=payload.target_lng,
    )
    await session.commit()
    await session.refresh(delivery)
    return _delivery_resp(delivery)


@router.post("/orders/{order_id}/status", response_model=DeliveryResponse)
async def update_delivery_status_endpoint(
    order_id: UUID,
    payload: DeliveryStatusUpdateRequest,
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> DeliveryResponse:
    """Advance delivery status (picked_up, in_transit, delivered)."""
    delivery = await advance_delivery_status(
        session,
        order_id=order_id,
        new_status=payload.status,
    )
    await session.commit()
    await session.refresh(delivery)
    return _delivery_resp(delivery)


@router.get("/orders/{order_id}", response_model=DeliveryResponse)
async def get_order_delivery_endpoint(
    order_id: UUID,
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> DeliveryResponse:
    """Get delivery tracking details and assigned rider."""
    delivery = await get_delivery_by_order(session, order_id)
    if delivery is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found")
    return _delivery_resp(delivery)
