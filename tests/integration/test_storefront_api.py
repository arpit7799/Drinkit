"""Integration tests for hyperlocal 10-minute ETA and Blinkit-style storefront API."""

from __future__ import annotations

from collections.abc import AsyncIterator
from decimal import Decimal
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.database import AsyncSessionFactory, get_db
from app.main import app
from app.models.address import FulfillmentCoverage
from app.models.catalog import Category, Product, ProductVariant, RegulatedClass, product_categories
from app.models.delivery import Courier
from app.models.inventory import FulfillmentLocation, InventoryBalance
from app.modules.pricing.service import set_variant_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def storefront_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with AsyncSessionFactory(bind=integration_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        async with AsyncSessionFactory(bind=integration_engine) as session:
            await session.execute(delete(product_categories))
            await session.execute(delete(Product))
            await session.execute(delete(Category))
            await session.commit()


@pytest.mark.asyncio
async def test_storefront_eta_and_home_feed(
    integration_engine: AsyncEngine,
    storefront_client: AsyncClient,
) -> None:
    postal = "400099"
    async with AsyncSessionFactory(bind=integration_engine) as session:
        loc = FulfillmentLocation(
            code=f"MUM-SF-{uuid4().hex[:6]}",
            name="Bandra West Dark Store",
            is_active=True,
        )
        session.add(loc)
        await session.flush()

        session.add(
            FulfillmentCoverage(
                location_id=loc.id,
                postal_code=postal,
                priority=1,
                is_active=True,
            )
        )
        session.add(
            Courier(
                name="Raju Rider",
                phone=f"+9198{uuid4().hex[:8]}",
                vehicle_type="scooter",
                is_active=True,
            )
        )

        cat = Category(
            name="Parody Lab",
            slug=f"parody-sf-{uuid4().hex[:6]}",
            regulated_class=RegulatedClass.PARODY_NOVELTY.value,
            min_age_required=18,
            is_parody=True,
            is_active=True,
            sort_order=1,
        )
        session.add(cat)
        await session.flush()

        prod = Product(
            name='Parody "Royal Afeem" Assam Tea',
            slug=f"parody-afeem-{uuid4().hex[:6]}",
            brand="Drinkit Prank Labs",
            description="Concentrated black Assam tea gag tin.",
            is_alcoholic=False,
            abv_percent=None,
            regulated_class=RegulatedClass.PARODY_NOVELTY.value,
            min_age_required=18,
            is_parody=True,
            parody_disclaimer="PRANK ITEM: 100% Assam black tea extract.",
            is_active=True,
            categories=[cat],
        )
        session.add(prod)
        await session.flush()

        var = ProductVariant(
            product_id=prod.id,
            sku=f"SF-PRK-{uuid4().hex[:6].upper()}",
            name="15g Gag Tin",
            quantity_value=Decimal("15"),
            quantity_unit="g",
            is_active=True,
        )
        session.add(var)
        await session.flush()

        await set_variant_price(session, variant_id=var.id, currency_code="INR", amount_minor=69000)
        session.add(
            InventoryBalance(
                location_id=loc.id,
                variant_id=var.id,
                on_hand_quantity=Decimal("25"),
                reserved_quantity=Decimal("0"),
            )
        )
        await session.commit()

    # 1. Serviceable ETA
    resp_eta = await storefront_client.get("/api/v1/storefront/eta", params={"postal_code": postal})
    assert resp_eta.status_code == 200
    eta_data = resp_eta.json()
    assert eta_data["serviceable"] is True
    assert eta_data["eta_minutes"] >= 8
    assert "Delivery in" in eta_data["eta_label"]

    # 2. Unserviceable ETA
    resp_unserv = await storefront_client.get(
        "/api/v1/storefront/eta", params={"postal_code": "999999"}
    )
    assert resp_unserv.status_code == 200
    assert resp_unserv.json()["serviceable"] is False

    # 3. Storefront Home feed
    resp_home = await storefront_client.get(
        "/api/v1/storefront/home", params={"postal_code": postal}
    )
    assert resp_home.status_code == 200
    home_data = resp_home.json()
    assert home_data["eta"]["serviceable"] is True
    assert len(home_data["banners"]) >= 3
    section_keys = {s["key"] for s in home_data["sections"]}
    assert "parody_prank_lab" in section_keys
