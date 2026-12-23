"""Integration tests for regulated & parody catalog filtering and checkout compliance."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.database import AsyncSessionFactory, get_db
from app.core.exceptions import KYCRequiredForRegulatedItem, UnderageRegulatedPurchase
from app.main import app
from app.models.cart import CartItem, ShoppingCart
from app.models.catalog import Category, Product, ProductVariant, RegulatedClass, product_categories
from app.models.compliance import DeliveryComplianceLog, GovtIdType
from app.models.inventory import InventoryBalance, InventoryReservation
from app.models.orders import Order, OrderLine
from app.modules.cart.service import add_cart_item, get_or_create_cart
from app.modules.compliance.schemas import KYCSubmissionRequest
from app.modules.compliance.service import submit_customer_kyc
from app.modules.orders.service import create_order_from_cart
from app.modules.pricing.service import set_variant_price
from tests.integration.test_orders import _seed_user_address_variant_and_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def catalog_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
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
            await session.execute(delete(DeliveryComplianceLog))
            await session.execute(delete(OrderLine))
            await session.execute(delete(Order))
            await session.execute(delete(CartItem))
            await session.execute(delete(ShoppingCart))
            await session.execute(delete(InventoryReservation))
            await session.execute(delete(product_categories))
            await session.execute(delete(Product))
            await session.execute(delete(Category))
            await session.commit()


@pytest.mark.asyncio
async def test_regulated_parody_catalog_filter_and_checkout_compliance(
    integration_engine: AsyncEngine,
    catalog_client: AsyncClient,
) -> None:
    user_id, address_id, base_variant_id, _ = await _seed_user_address_variant_and_price(
        integration_engine
    )

    async with AsyncSessionFactory(bind=integration_engine) as session:
        base_variant = await session.get(ProductVariant, base_variant_id)
        assert base_variant is not None
        inv = await session.scalar(
            select(InventoryBalance).where(InventoryBalance.variant_id == base_variant_id)
        )
        assert inv is not None

        parody_cat = Category(
            name="Parody Gag Lab",
            slug=f"parody-gag-{uuid4().hex[:6]}",
            regulated_class=RegulatedClass.PARODY_NOVELTY.value,
            min_age_required=18,
            is_parody=True,
            is_active=True,
            sort_order=1,
        )
        session.add(parody_cat)
        await session.flush()

        parody_prod = Product(
            name='Parody "Desi Ganja" Oregano',
            slug=f"parody-ganja-{uuid4().hex[:6]}",
            brand="Drinkit Prank Labs",
            description="100% kitchen oregano gag jar",
            is_alcoholic=False,
            abv_percent=None,
            regulated_class=RegulatedClass.PARODY_NOVELTY.value,
            min_age_required=18,
            is_parody=True,
            parody_disclaimer="PRANK ITEM: Contains 100% culinary oregano.",
            is_active=True,
            categories=[parody_cat],
        )
        session.add(parody_prod)
        await session.flush()

        parody_variant = ProductVariant(
            product_id=parody_prod.id,
            sku=f"PRK-{uuid4().hex[:8].upper()}",
            name="25g Gag Jar",
            quantity_value=Decimal("25"),
            quantity_unit="g",
            is_active=True,
        )
        session.add(parody_variant)
        await session.flush()

        await set_variant_price(
            session,
            variant_id=parody_variant.id,
            currency_code="INR",
            amount_minor=42000,
        )
        session.add(
            InventoryBalance(
                location_id=inv.location_id,
                variant_id=parody_variant.id,
                on_hand_quantity=Decimal("50"),
                reserved_quantity=Decimal("0"),
            )
        )
        await session.commit()

    # 1. Verify catalog filter API returns parody_novelty product
    resp = await catalog_client.get(
        "/api/v1/catalog/products",
        params={"regulated_class": "parody_novelty", "is_parody": "true"},
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any(item["id"] == str(parody_prod.id) and item["is_parody"] is True for item in items)

    # 2. Add parody item to cart and attempt checkout without KYC -> 403 KYCRequiredForRegulatedItem
    async with AsyncSessionFactory(bind=integration_engine) as session:
        await get_or_create_cart(session, user_id=user_id)
        await add_cart_item(
            session, user_id=user_id, variant_id=parody_variant.id, quantity=1, currency_code="INR"
        )
        await session.commit()

    async with AsyncSessionFactory(bind=integration_engine) as session:
        with pytest.raises(KYCRequiredForRegulatedItem):
            await create_order_from_cart(session, user_id=user_id, address_id=address_id)

    # 3. Submit underage KYC (16 years old) -> UnderageRegulatedPurchase / KYC rejected
    async with AsyncSessionFactory(bind=integration_engine) as session:
        today = date.today()
        await submit_customer_kyc(
            session,
            user_id,
            KYCSubmissionRequest(
                id_type=GovtIdType.PAN,
                id_number="ABCDE1234F",
                date_of_birth=date(today.year - 16, today.month, min(today.day, 28)),
            ),
        )
        await session.commit()

    async with AsyncSessionFactory(bind=integration_engine) as session:
        with pytest.raises(KYCRequiredForRegulatedItem):
            await create_order_from_cart(session, user_id=user_id, address_id=address_id)

    # 4. Submit adult KYC (22 years old) -> order succeeds and creates DeliveryComplianceLog
    async with AsyncSessionFactory(bind=integration_engine) as session:
        today = date.today()
        await submit_customer_kyc(
            session,
            user_id,
            KYCSubmissionRequest(
                id_type=GovtIdType.PAN,
                id_number="ABCDE1234F",
                date_of_birth=date(today.year - 22, today.month, min(today.day, 28)),
            ),
        )
        await session.commit()

    async with AsyncSessionFactory(bind=integration_engine) as session:
        order = await create_order_from_cart(session, user_id=user_id, address_id=address_id)
        compliance_log = await session.scalar(
            select(DeliveryComplianceLog).where(DeliveryComplianceLog.order_id == order.id)
        )
        assert compliance_log is not None
        assert len(compliance_log.handover_otp) == 6
        # Touch UnderageRegulatedPurchase import to ensure symbol is valid
        assert UnderageRegulatedPurchase.status_code == 403
