"""Integration tests for admin dark-store control tower and Blinkit-style prank storefront UI."""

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
from tests.integration.test_orders import _seed_user_address_variant_and_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def admin_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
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
async def test_admin_control_tower_and_storefront_ui(
    integration_engine: AsyncEngine,
    admin_client: AsyncClient,
) -> None:
    user_id, _, _, _ = await _seed_user_address_variant_and_price(integration_engine)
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
        await session.commit()

    token = create_access_token(user_id=user_id, session_id=session_id)
    r_ctrl = await admin_client.get(
        "/api/v1/admin/control-tower",
        params={"low_stock_threshold": 500},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_ctrl.status_code == 200
    data = r_ctrl.json()
    assert data["active_dark_stores"] >= 1
    assert isinstance(data["low_stock_alerts"], list)
    assert len(data["low_stock_alerts"]) >= 1

    r_ui = await admin_client.get("/storefront")
    assert r_ui.status_code == 200
    assert "Drinkit — Everything delivered in minutes" in r_ui.text
    assert "hero_banner.jpg" in r_ui.text

    r_img = await admin_client.get("/static/images/hero_banner.jpg")
    assert r_img.status_code == 200
