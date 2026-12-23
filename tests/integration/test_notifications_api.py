"""Integration tests for outbox-to-notification dispatch and customer notification feed."""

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
from tests.integration.test_orders import _seed_user_address_variant_and_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def notif_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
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
async def test_outbox_sync_and_notifications_feed(
    integration_engine: AsyncEngine,
    notif_client: AsyncClient,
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
            session, user_id=user_id, variant_id=variant_id, quantity=1, currency_code="INR"
        )
        await session.commit()

    async with AsyncSessionFactory(bind=integration_engine) as session:
        await create_order_from_cart(session, user_id=user_id, address_id=address_id)

    token = create_access_token(user_id=user_id, session_id=session_id)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Sync outbox events into notifications
    r_sync = await notif_client.post("/api/v1/notifications/sync-outbox", headers=headers)
    assert r_sync.status_code == 200
    assert r_sync.json()["notifications_created"] >= 1

    # 2. Idempotent second sync creates 0 duplicates
    r_sync2 = await notif_client.post("/api/v1/notifications/sync-outbox", headers=headers)
    assert r_sync2.status_code == 200
    assert r_sync2.json()["notifications_created"] == 0

    # 3. Fetch notification feed
    r_list = await notif_client.get("/api/v1/notifications", headers=headers)
    assert r_list.status_code == 200
    items = r_list.json()
    assert len(items) >= 1
    assert any(i["event_type"] == "order.created" for i in items)
