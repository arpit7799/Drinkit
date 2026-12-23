"""Integration tests for post-order support, 1-tap instant refunds, and ratings."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.database import AsyncSessionFactory, get_db
from app.core.security import create_access_token, hash_refresh_token
from app.main import app
from app.models.auth import AuthSession
from app.modules.cart.service import add_cart_item, get_or_create_cart
from app.modules.orders.service import create_order_from_cart
from app.modules.promotions.service import get_or_create_loyalty_account
from tests.integration.test_orders import _seed_user_address_variant_and_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def support_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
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
async def test_instant_refund_and_order_rating_flow(
    integration_engine: AsyncEngine,
    support_client: AsyncClient,
) -> None:
    user_id, address_id, variant_id, _ = await _seed_user_address_variant_and_price(
        integration_engine
    )
    session_id = uuid4()
    now = datetime.now(UTC)

    async with AsyncSessionFactory(bind=integration_engine) as session:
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
        await get_or_create_cart(session, user_id=user_id)
        await add_cart_item(
            session, user_id=user_id, variant_id=variant_id, quantity=2, currency_code="INR"
        )
        await session.commit()

    async with AsyncSessionFactory(bind=integration_engine) as session:
        order = await create_order_from_cart(session, user_id=user_id, address_id=address_id)
        line_id = order.lines[0].id

    token = create_access_token(user_id=user_id, session_id=session_id)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Report damaged item with 1-tap instant refund
    r_issue = await support_client.post(
        f"/api/v1/support/orders/{order.id}/issues",
        json={
            "order_line_id": str(line_id),
            "issue_type": "damaged_item",
            "description": "Bottle cap seal was loose",
            "auto_refund": True,
        },
        headers=headers,
    )
    assert r_issue.status_code == 201
    ticket = r_issue.json()
    assert ticket["resolution_status"] == "instant_refunded"
    assert ticket["refund_amount_minor"] == order.lines[0].line_total_minor
    assert ticket["loyalty_points_credited"] >= 1

    # Verify loyalty balance increased
    async with AsyncSessionFactory(bind=integration_engine) as session:
        acct = await get_or_create_loyalty_account(session, user_id)
        assert acct.points_balance >= ticket["loyalty_points_credited"]

    # 2. List tickets
    r_list = await support_client.get("/api/v1/support/tickets", headers=headers)
    assert r_list.status_code == 200
    assert len(r_list.json()) >= 1

    # 3. Rate order, packing, and rider + tip
    r_rate = await support_client.post(
        f"/api/v1/support/orders/{order.id}/rate",
        json={
            "order_score": 5,
            "packing_score": 4,
            "rider_score": 5,
            "tip_minor": 3000,
            "comment": "Arrived in 9 mins!",
        },
        headers=headers,
    )
    assert r_rate.status_code == 200
    assert r_rate.json()["order_score"] == 5
    assert r_rate.json()["tip_minor"] == 3000
