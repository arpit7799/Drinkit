"""Integration tests for dynamic surge pricing, small-cart fees, and cart quote nudges."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.database import AsyncSessionFactory, get_db
from app.core.security import create_access_token, hash_refresh_token
from app.main import app
from app.models.auth import AuthSession, User
from app.modules.cart.service import add_cart_item, get_or_create_cart
from app.modules.memberships.schemas import MembershipPlanCreateRequest
from app.modules.memberships.service import create_membership_plan, subscribe_to_plan
from app.modules.pricing.service import set_variant_price
from tests.integration.test_orders import _seed_user_address_variant_and_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def quote_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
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


@pytest.mark.asyncio
async def test_public_fee_quote_and_vip_cart_quote(
    integration_engine: AsyncEngine,
    quote_client: AsyncClient,
) -> None:
    # 1. Public small-cart + rain surge quote
    resp_small = await quote_client.get(
        "/api/v1/catalog/fees/quote",
        params={"subtotal_minor": 5000, "is_rain_surge": "true"},
    )
    assert resp_small.status_code == 200
    small_data = resp_small.json()
    assert small_data["small_cart_fee_minor"] == 2000
    assert small_data["handling_fee_minor"] == 400
    assert small_data["surge_fee_minor"] >= 1500
    assert "small-cart fee" in small_data["nudge_message"]

    # 2. Authenticated VIP cart quote
    user_id, _, variant_id, _ = await _seed_user_address_variant_and_price(integration_engine)
    session_id = uuid4()
    now = datetime.now(UTC)

    async with AsyncSessionFactory(bind=integration_engine) as session:
        user = await session.get(User, user_id)
        assert user is not None
        session.add(
            AuthSession(
                id=session_id,
                user_id=user_id,
                refresh_token_hash=hash_refresh_token(uuid4().hex),
                token_family_id=uuid4(),
                expires_at=now + timedelta(days=30),
                last_used_at=now,
            )
        )
        await set_variant_price(
            session, variant_id=variant_id, currency_code="INR", amount_minor=25000
        )
        plan = await create_membership_plan(
            session,
            MembershipPlanCreateRequest(
                code=f"VIP_Q_{uuid4().hex[:6].upper()}",
                name="Drinkit VIP",
                duration_days=30,
                price_minor=19900,
                free_delivery_min_order_minor=19900,
                points_multiplier=Decimal("2.0"),
            ),
        )
        await subscribe_to_plan(session, customer_id=user_id, plan_id=plan.id)
        await get_or_create_cart(session, user_id=user_id)
        await add_cart_item(
            session, user_id=user_id, variant_id=variant_id, quantity=1, currency_code="INR"
        )
        await session.commit()

    token = create_access_token(user_id=user_id, session_id=session_id)
    resp_quote = await quote_client.get(
        "/api/v1/cart/quote",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp_quote.status_code == 200
    q = resp_quote.json()
    assert q["cart"]["subtotal_minor"] == 25000
    assert q["fees"]["vip_delivery_waived_minor"] == 2900
    assert q["fees"]["effective_delivery_fee_minor"] == 0
    assert "You saved" in q["fees"]["nudge_message"]
