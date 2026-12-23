"""Pydantic schemas for dark-store ops control tower and analytics."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class LowStockAlertItem(BaseModel):
    location_id: UUID
    location_code: str
    variant_id: UUID
    sku: str
    available_quantity: Decimal


class ControlTowerOverviewResponse(BaseModel):
    total_orders: int
    total_gmv_minor: int
    active_dark_stores: int
    active_fulfillment_tasks: int
    active_couriers: int
    active_vip_memberships: int
    total_support_tickets: int
    average_order_rating: float | None = None
    low_stock_alerts: list[LowStockAlertItem] = Field(default_factory=list)
