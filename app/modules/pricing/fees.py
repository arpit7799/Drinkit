"""Dynamic Blinkit-style surge pricing, handling fees, and cart nudge calculations."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.address import FulfillmentCoverage
from app.models.inventory import FulfillmentLocation
from app.models.warehouse import OrderFulfillmentTask
from app.modules.addresses.service import normalize_postal_code
from app.modules.memberships.service import evaluate_membership_order_benefits

BASE_DELIVERY_FEE_MINOR = 2900  # ₹29.00
SMALL_CART_THRESHOLD_MINOR = 9900  # ₹99.00
SMALL_CART_FEE_MINOR = 2000  # ₹20.00
HANDLING_FEE_MINOR = 400  # ₹4.00
LATE_NIGHT_SURGE_MINOR = 1500  # ₹15.00
HIGH_DEMAND_SURGE_MINOR = 1000  # ₹10.00
RAIN_SURGE_MINOR = 1500  # ₹15.00


class FeeQuote(BaseModel):
    """Breakdown of dynamic delivery, handling, small-cart, and surge fees."""

    subtotal_minor: int
    base_delivery_fee_minor: int
    small_cart_fee_minor: int
    handling_fee_minor: int
    surge_fee_minor: int
    surge_reason: str | None = None
    vip_delivery_waived_minor: int = 0
    effective_delivery_fee_minor: int
    total_fees_minor: int
    nudge_message: str | None = None


async def calculate_cart_fee_quote(
    session: AsyncSession,
    *,
    customer_id: UUID | None,
    subtotal_minor: int,
    postal_code: str | None = None,
    is_rain_surge: bool = False,
    now: datetime | None = None,
) -> FeeQuote:
    """Calculate Blinkit-style dynamic fees, VIP waivers, and cart nudges."""
    if subtotal_minor <= 0:
        return FeeQuote(
            subtotal_minor=0,
            base_delivery_fee_minor=0,
            small_cart_fee_minor=0,
            handling_fee_minor=0,
            surge_fee_minor=0,
            effective_delivery_fee_minor=0,
            total_fees_minor=0,
            nudge_message="Add items to your cart for 10-minute delivery!",
        )

    current_time = now or datetime.now(UTC)
    hour = current_time.hour
    is_late_night = hour >= 23 or hour < 5

    small_cart_fee_minor = (
        SMALL_CART_FEE_MINOR if subtotal_minor < SMALL_CART_THRESHOLD_MINOR else 0
    )
    handling_fee_minor = HANDLING_FEE_MINOR

    surge_fee_minor = 0
    surge_reasons: list[str] = []

    if is_late_night:
        surge_fee_minor += LATE_NIGHT_SURGE_MINOR
        surge_reasons.append("Late-night fee")

    if is_rain_surge:
        surge_fee_minor += RAIN_SURGE_MINOR
        surge_reasons.append("Weather surge")

    if postal_code:
        normalized_postal = normalize_postal_code(postal_code)
        location_id = await session.scalar(
            select(FulfillmentLocation.id)
            .join(FulfillmentCoverage, FulfillmentCoverage.location_id == FulfillmentLocation.id)
            .where(
                FulfillmentCoverage.postal_code == normalized_postal,
                FulfillmentCoverage.is_active.is_(True),
                FulfillmentLocation.is_active.is_(True),
            )
            .order_by(FulfillmentCoverage.priority.asc())
        )
        if location_id is not None:
            queue_count = int(
                await session.scalar(
                    select(func.count(OrderFulfillmentTask.id)).where(
                        OrderFulfillmentTask.fulfillment_location_id == location_id,
                        OrderFulfillmentTask.status.in_(["pending", "picking", "picked", "packed"]),
                    )
                )
                or 0
            )
            if queue_count >= 6:
                surge_fee_minor += HIGH_DEMAND_SURGE_MINOR
                surge_reasons.append("High dark-store demand")

    vip_delivery_waived_minor = 0
    effective_delivery_fee_minor = BASE_DELIVERY_FEE_MINOR
    nudge_message: str | None = None

    if customer_id is not None:
        (
            effective_delivery_fee_minor,
            vip_delivery_waived_minor,
            _,
            active_membership,
        ) = await evaluate_membership_order_benefits(
            session,
            customer_id=customer_id,
            order_subtotal_minor=subtotal_minor,
            proposed_delivery_fee_minor=BASE_DELIVERY_FEE_MINOR,
        )
        if active_membership is not None:
            if vip_delivery_waived_minor > 0:
                nudge_message = (
                    f"You saved ₹{vip_delivery_waived_minor / 100:.0f} "
                    f"with {active_membership.plan.name}!"
                )
            else:
                remaining = active_membership.plan.free_delivery_min_order_minor - subtotal_minor
                if remaining > 0:
                    nudge_message = f"Add ₹{remaining / 100:.0f} more for FREE VIP delivery!"
        elif subtotal_minor < SMALL_CART_THRESHOLD_MINOR:
            diff = SMALL_CART_THRESHOLD_MINOR - subtotal_minor
            nudge_message = f"Add ₹{diff / 100:.0f} more to avoid the ₹20 small-cart fee!"
    elif subtotal_minor < SMALL_CART_THRESHOLD_MINOR:
        diff = SMALL_CART_THRESHOLD_MINOR - subtotal_minor
        nudge_message = f"Add ₹{diff / 100:.0f} more to avoid the ₹20 small-cart fee!"

    total_fees_minor = (
        effective_delivery_fee_minor + small_cart_fee_minor + handling_fee_minor + surge_fee_minor
    )

    return FeeQuote(
        subtotal_minor=subtotal_minor,
        base_delivery_fee_minor=BASE_DELIVERY_FEE_MINOR,
        small_cart_fee_minor=small_cart_fee_minor,
        handling_fee_minor=handling_fee_minor,
        surge_fee_minor=surge_fee_minor,
        surge_reason=", ".join(surge_reasons) if surge_reasons else None,
        vip_delivery_waived_minor=vip_delivery_waived_minor,
        effective_delivery_fee_minor=effective_delivery_fee_minor,
        total_fees_minor=total_fees_minor,
        nudge_message=nudge_message,
    )
