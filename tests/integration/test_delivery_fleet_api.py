"""Integration tests for rider fleet GPS pings, nearest-rider auto-dispatch, and tracking."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.database import AsyncSessionFactory, get_db
from app.core.security import create_access_token, hash_refresh_token
from app.main import app
from app.models.auth import AuthSession
from app.models.delivery import Courier, Delivery
from app.modules.cart.service import add_cart_item, get_or_create_cart
from app.modules.orders.service import create_order_from_cart
from tests.integration.test_orders import _seed_user_address_variant_and_price

pytestmark = pytest.mark.integration


@pytest.fixture
async def fleet_client(integration_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with AsyncSessionFactory(bind=integration_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncSessionFactory(bind=integration_engine) as session:
        await session.execute(delete(Delivery))
        await session.execute(delete(Courier))
        await session.commit()
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        async with AsyncSessionFactory(bind=integration_engine) as session:
            await session.execute(delete(Delivery))
            await session.execute(delete(Courier))
            await session.commit()


@pytest.mark.asyncio
async def test_fleet_gps_ping_and_nearest_auto_dispatch(
    integration_engine: AsyncEngine,
    fleet_client: AsyncClient,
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
        order = await create_order_from_cart(session, user_id=user_id, address_id=address_id)

    token = create_access_token(user_id=user_id, session_id=session_id)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Register two couriers: one far, one near Mumbai Central (19.0760, 72.8777)
    r_far = await fleet_client.post(
        "/api/v1/delivery/couriers",
        json={"name": "Far Rider", "phone": f"+9198{uuid4().hex[:8]}", "vehicle_type": "bike"},
        headers=headers,
    )
    assert r_far.status_code == 201
    far_id = r_far.json()["id"]

    r_near = await fleet_client.post(
        "/api/v1/delivery/couriers",
        json={
            "name": "Near Rider",
            "phone": f"+9197{uuid4().hex[:8]}",
            "vehicle_type": "scooter",
        },
        headers=headers,
    )
    assert r_near.status_code == 201
    near_id = r_near.json()["id"]

    # 2. Ping GPS coordinates
    await fleet_client.post(
        f"/api/v1/delivery/couriers/{far_id}/ping",
        json={"lat": 28.6139, "lng": 77.2090},  # Delhi
        headers=headers,
    )
    await fleet_client.post(
        f"/api/v1/delivery/couriers/{near_id}/ping",
        json={"lat": 19.0765, "lng": 72.8780},  # 50m away from target
        headers=headers,
    )

    # 3. Auto-dispatch nearest courier
    r_disp = await fleet_client.post(
        f"/api/v1/delivery/orders/{order.id}/auto-dispatch",
        json={"target_lat": 19.0760, "target_lng": 72.8777},
        headers=headers,
    )
    assert r_disp.status_code == 200
    disp_data = r_disp.json()
    assert disp_data["courier_id"] == near_id
    assert disp_data["status"] == "assigned"
    assert disp_data["tracking_number"].startswith("DRK-")

    # 4. Advance delivery status to delivered
    for st in ("picked_up", "in_transit", "delivered"):
        r_st = await fleet_client.post(
            f"/api/v1/delivery/orders/{order.id}/status",
            json={"status": st},
            headers=headers,
        )
        assert r_st.status_code == 200
        assert r_st.json()["status"] == st

    r_get = await fleet_client.get(f"/api/v1/delivery/orders/{order.id}", headers=headers)
    assert r_get.status_code == 200
    assert r_get.json()["actual_delivery_at"] is not None
