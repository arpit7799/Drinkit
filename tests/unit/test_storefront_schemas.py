"""Unit tests for hyperlocal ETA and storefront merchandising schemas."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from app.modules.storefront.schemas import (
    StorefrontBanner,
    StorefrontETAResponse,
    StorefrontHomeResponse,
    StorefrontProductCard,
    StorefrontSection,
)


def test_storefront_eta_and_home_schemas() -> None:
    eta = StorefrontETAResponse(
        serviceable=True,
        postal_code="400001",
        dark_store_id=uuid4(),
        dark_store_code="MUM-CENTRAL-01",
        dark_store_name="Mumbai Central Dark Store",
        eta_minutes=11,
        eta_label="Delivery in 11 mins",
        active_queue_tasks=2,
        available_couriers=3,
        is_late_night=False,
        surge_reason=None,
    )
    assert eta.serviceable is True
    assert eta.eta_label == "Delivery in 11 mins"

    card = StorefrontProductCard(
        product_id=uuid4(),
        variant_id=uuid4(),
        sku="DRK-PRK-01",
        name='Parody "Desi Ganja" Oregano Jar',
        slug="parody-desi-ganja",
        brand="Drinkit Prank Labs",
        variant_name="25g Gag Jar",
        price_minor=42000,
        currency_code="INR",
        in_stock=True,
        stock_quantity=Decimal("50"),
        is_alcoholic=False,
        regulated_class="parody_novelty",
        min_age_required=18,
        is_parody=True,
        parody_disclaimer="PRANK ITEM: Contains 100% culinary oregano.",
    )
    home = StorefrontHomeResponse(
        eta=eta,
        banners=[
            StorefrontBanner(
                id="b1",
                title="10-Min Drop",
                subtitle="Fast delivery",
                badge="11 MINS",
                cta_category_slug="spirits-whiskey",
                theme_color="#0C831F",
            )
        ],
        categories=[],
        sections=[
            StorefrontSection(
                key="parody_prank_lab",
                title="Prank Novelty Lab",
                subtitle="Gag items",
                items=[card],
            )
        ],
    )
    assert len(home.sections) == 1
    assert home.sections[0].items[0].is_parody is True
