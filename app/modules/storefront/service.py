"""Hyperlocal 10-minute ETA engine and Blinkit-style storefront merchandising service."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.address import FulfillmentCoverage
from app.models.catalog import Product, ProductVariant, RegulatedClass
from app.models.delivery import Courier
from app.models.inventory import FulfillmentLocation, InventoryBalance
from app.models.pricing import VariantPrice
from app.models.warehouse import OrderFulfillmentTask
from app.modules.addresses.service import normalize_postal_code
from app.modules.catalog.schemas import CategoryResponse
from app.modules.catalog.service import list_active_categories
from app.modules.storefront.schemas import (
    StorefrontBanner,
    StorefrontETAResponse,
    StorefrontHomeResponse,
    StorefrontProductCard,
    StorefrontSection,
)

BASE_ETA_MINUTES = 8


async def calculate_hyperlocal_eta(
    session: AsyncSession,
    *,
    postal_code: str,
    now: datetime | None = None,
) -> StorefrontETAResponse:
    """Compute live Blinkit-style delivery ETA from dark-store queue and courier supply."""
    normalized_postal = normalize_postal_code(postal_code)
    current_time = now or datetime.now(UTC)
    hour = current_time.hour
    is_late_night = hour >= 23 or hour < 5

    location = await session.scalar(
        select(FulfillmentLocation)
        .join(FulfillmentCoverage, FulfillmentCoverage.location_id == FulfillmentLocation.id)
        .where(
            FulfillmentCoverage.postal_code == normalized_postal,
            FulfillmentCoverage.is_active.is_(True),
            FulfillmentLocation.is_active.is_(True),
        )
        .order_by(FulfillmentCoverage.priority.asc(), FulfillmentLocation.created_at.asc())
    )
    if location is None:
        return StorefrontETAResponse(
            serviceable=False,
            postal_code=normalized_postal,
            eta_minutes=0,
            eta_label="Currently unserviceable in your area",
            is_late_night=is_late_night,
        )

    active_tasks_count = int(
        await session.scalar(
            select(func.count(OrderFulfillmentTask.id)).where(
                OrderFulfillmentTask.fulfillment_location_id == location.id,
                OrderFulfillmentTask.status.in_(["pending", "picking", "picked", "packed"]),
            )
        )
        or 0
    )

    available_couriers = int(
        await session.scalar(select(func.count(Courier.id)).where(Courier.is_active.is_(True))) or 0
    )

    eta_minutes = BASE_ETA_MINUTES
    queue_penalty = min(8, active_tasks_count // 2)
    eta_minutes += queue_penalty

    surge_reasons: list[str] = []
    if queue_penalty >= 3:
        surge_reasons.append("High dark-store order volume")
    if available_couriers == 0:
        eta_minutes += 3
        surge_reasons.append("Limited riders nearby")
    if is_late_night:
        eta_minutes += 2
        surge_reasons.append("Late-night dispatch")

    return StorefrontETAResponse(
        serviceable=True,
        postal_code=normalized_postal,
        dark_store_id=location.id,
        dark_store_code=location.code,
        dark_store_name=location.name,
        eta_minutes=eta_minutes,
        eta_label=f"Delivery in {eta_minutes} mins",
        active_queue_tasks=active_tasks_count,
        available_couriers=available_couriers,
        is_late_night=is_late_night,
        surge_reason=", ".join(surge_reasons) if surge_reasons else None,
    )


def _build_default_banners(eta: StorefrontETAResponse) -> list[StorefrontBanner]:
    eta_badge = f"{eta.eta_minutes} MINS" if eta.serviceable else "COMING SOON"
    return [
        StorefrontBanner(
            id="banner-instant-drop",
            title="Chilled Spirits, Smokes & Ice in Minutes",
            subtitle="Age-verified doorstep delivery from your nearest dark store",
            badge=eta_badge,
            cta_category_slug="spirits-whiskey",
            theme_color="#0C831F",
        ),
        StorefrontBanner(
            id="banner-hangover-ice",
            title="Hangover Relief & Crystal Ice Bags",
            subtitle="PartySmart, ORS electrolytes, 2kg ice bags & chilled mixers",
            badge="PARTY RECOVERY",
            cta_category_slug="hangover-recovery",
            theme_color="#0284C7",
        ),
        StorefrontBanner(
            id="banner-vip-club",
            title="Join Drinkit VIP — Free Delivery Above ₹199",
            subtitle="Unlock 2x Liver Points & priority dark-store picking",
            badge="VIP CLUB",
            cta_category_slug=None,
            theme_color="#B45309",
        ),
    ]


async def get_storefront_home(
    session: AsyncSession,
    *,
    postal_code: str,
    now: datetime | None = None,
) -> StorefrontHomeResponse:
    """Build the hyperlocal Blinkit-style home storefront feed for a postal code."""
    eta = await calculate_hyperlocal_eta(session, postal_code=postal_code, now=now)
    categories = [CategoryResponse.model_validate(c) for c in await list_active_categories(session)]

    products_res = await session.scalars(
        select(Product)
        .where(
            Product.is_active.is_(True),
            select(ProductVariant.id)
            .where(ProductVariant.product_id == Product.id, ProductVariant.is_active.is_(True))
            .exists(),
        )
        .options(selectinload(Product.variants))
        .order_by(Product.name.asc())
        .limit(60)
    )
    products = list(products_res.all())

    variant_ids: list[UUID] = []
    for product in products:
        active_variants = [v for v in product.variants if v.is_active]
        if active_variants:
            variant_ids.append(active_variants[0].id)

    price_map: dict[UUID, tuple[int, str]] = {}
    stock_map: dict[UUID, Decimal] = {}

    if variant_ids:
        prices = await session.scalars(
            select(VariantPrice).where(
                VariantPrice.variant_id.in_(variant_ids),
                VariantPrice.is_active.is_(True),
            )
        )
        for p in prices.all():
            if p.variant_id not in price_map:
                price_map[p.variant_id] = (p.amount_minor, p.currency_code)

        if eta.dark_store_id is not None:
            balances = await session.scalars(
                select(InventoryBalance).where(
                    InventoryBalance.location_id == eta.dark_store_id,
                    InventoryBalance.variant_id.in_(variant_ids),
                )
            )
            for b in balances.all():
                available = max(Decimal("0"), b.on_hand_quantity - b.reserved_quantity)
                stock_map[b.variant_id] = available

    cards: list[StorefrontProductCard] = []
    for product in products:
        active_variants = [v for v in product.variants if v.is_active]
        if not active_variants:
            continue
        variant = active_variants[0]
        price_info = price_map.get(variant.id)
        stock_qty = stock_map.get(variant.id, Decimal("0"))
        cards.append(
            StorefrontProductCard(
                product_id=product.id,
                variant_id=variant.id,
                sku=variant.sku,
                name=product.name,
                slug=product.slug,
                brand=product.brand,
                variant_name=variant.name,
                price_minor=price_info[0] if price_info else None,
                currency_code=price_info[1] if price_info else "INR",
                in_stock=stock_qty > 0,
                stock_quantity=stock_qty,
                is_alcoholic=product.is_alcoholic,
                regulated_class=product.regulated_class,
                min_age_required=product.min_age_required,
                is_parody=product.is_parody,
                parody_disclaimer=product.parody_disclaimer,
            )
        )

    whisky_cards = [c for c in cards if c.regulated_class == RegulatedClass.ALCOHOL.value]
    smokes_cards = [
        c
        for c in cards
        if c.regulated_class
        in {
            RegulatedClass.CIGARETTES.value,
            RegulatedClass.CIGARS.value,
            RegulatedClass.TOBACCO.value,
        }
    ]
    mixer_cards = [c for c in cards if c.regulated_class == RegulatedClass.STANDARD.value]

    sections: list[StorefrontSection] = []
    if whisky_cards:
        sections.append(
            StorefrontSection(
                key="whisky_and_daru",
                title="Whisky, Daru & Chilled Spirits",
                subtitle="21+ KYC verified Scotch, Single Malts, Bourbon & Desi Classics",
                items=whisky_cards,
            )
        )
    if smokes_cards:
        sections.append(
            StorefrontSection(
                key="smokes_and_cigars",
                title="Cigarettes, Cigars & Rolling",
                subtitle="18+ classic packs, Cuban cigars & rolling essentials",
                items=smokes_cards,
            )
        )
    if mixer_cards:
        sections.append(
            StorefrontSection(
                key="hangover_ice_and_mixers",
                title="Hangover Relief, Ice Bags & Mixers",
                subtitle="PartySmart, ORS shots, 2kg ice bags, tonic & chakhna",
                items=mixer_cards,
            )
        )

    return StorefrontHomeResponse(
        eta=eta,
        banners=_build_default_banners(eta),
        categories=categories,
        sections=sections,
    )
