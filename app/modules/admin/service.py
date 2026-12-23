"""Dark-store ops control tower metrics and low-stock alerting service."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import ProductVariant
from app.models.delivery import Courier
from app.models.inventory import FulfillmentLocation, InventoryBalance
from app.models.membership import CustomerMembership
from app.models.orders import Order
from app.models.support import OrderRating, SupportTicket
from app.models.warehouse import OrderFulfillmentTask
from app.modules.admin.schemas import ControlTowerOverviewResponse, LowStockAlertItem


async def get_control_tower_overview(
    session: AsyncSession,
    *,
    low_stock_threshold: Decimal = Decimal("10"),
) -> ControlTowerOverviewResponse:
    """Aggregate real-time Blinkit-style dark-store ops, fleet, VIP, and support KPIs."""
    total_orders = int(await session.scalar(select(func.count(Order.id))) or 0)
    total_gmv_minor = int(
        await session.scalar(select(func.coalesce(func.sum(Order.total_minor), 0))) or 0
    )
    active_dark_stores = int(
        await session.scalar(
            select(func.count(FulfillmentLocation.id)).where(
                FulfillmentLocation.is_active.is_(True)
            )
        )
        or 0
    )
    active_tasks = int(
        await session.scalar(
            select(func.count(OrderFulfillmentTask.id)).where(
                OrderFulfillmentTask.status.in_(["pending", "picking", "picked", "packed"])
            )
        )
        or 0
    )
    active_couriers = int(
        await session.scalar(select(func.count(Courier.id)).where(Courier.is_active.is_(True))) or 0
    )
    active_vips = int(
        await session.scalar(
            select(func.count(CustomerMembership.id)).where(CustomerMembership.status == "active")
        )
        or 0
    )
    total_tickets = int(await session.scalar(select(func.count(SupportTicket.id))) or 0)
    avg_rating_raw = await session.scalar(select(func.avg(OrderRating.order_score)))
    avg_rating = round(float(avg_rating_raw), 2) if avg_rating_raw is not None else None

    low_stock_rows = await session.execute(
        select(
            InventoryBalance.location_id,
            FulfillmentLocation.code,
            InventoryBalance.variant_id,
            ProductVariant.sku,
            (InventoryBalance.on_hand_quantity - InventoryBalance.reserved_quantity).label(
                "available_qty"
            ),
        )
        .join(FulfillmentLocation, FulfillmentLocation.id == InventoryBalance.location_id)
        .join(ProductVariant, ProductVariant.id == InventoryBalance.variant_id)
        .where(
            (InventoryBalance.on_hand_quantity - InventoryBalance.reserved_quantity)
            <= low_stock_threshold
        )
        .order_by((InventoryBalance.on_hand_quantity - InventoryBalance.reserved_quantity).asc())
        .limit(20)
    )
    alerts = [
        LowStockAlertItem(
            location_id=row.location_id,
            location_code=row.code,
            variant_id=row.variant_id,
            sku=row.sku,
            available_quantity=row.available_qty,
        )
        for row in low_stock_rows.all()
    ]

    return ControlTowerOverviewResponse(
        total_orders=total_orders,
        total_gmv_minor=total_gmv_minor,
        active_dark_stores=active_dark_stores,
        active_fulfillment_tasks=active_tasks,
        active_couriers=active_couriers,
        active_vip_memberships=active_vips,
        total_support_tickets=total_tickets,
        average_order_rating=avg_rating,
        low_stock_alerts=alerts,
    )
