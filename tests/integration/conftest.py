"""Shared PostgreSQL integration fixtures."""

import pytest
import pytest_asyncio
from sqlalchemy import delete, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.database import Base
from app.models.cart import CartItem, ShoppingCart
from app.models.compliance import (
    CustomerKYC,
    DeliveryComplianceLog,
    DryDaySchedule,
    StateAlcoholRegulation,
)
from app.models.inventory import InventoryReservation
from app.models.membership import (
    CustomerMembership,
    MembershipBenefitLog,
    MembershipPlan,
)
from app.models.notification import NotificationLog
from app.models.orders import Order, OrderLine
from app.models.outbox_event import OutboxEvent
from app.models.party import (
    PartyCartItem,
    PartyPack,
    PartyPackItem,
    PartyParticipant,
    PartySession,
)
from app.models.promotions_tax import (
    Coupon,
    CouponUsage,
    LoyaltyAccount,
    LoyaltyTransaction,
    TaxJurisdiction,
    TaxRate,
)
from app.models.support import OrderRating, SupportTicket
from app.models.warehouse import FulfillmentTaskItem, OrderFulfillmentTask, WarehouseBin


@pytest_asyncio.fixture(scope="module")
async def integration_engine() -> AsyncEngine:
    settings = get_settings()
    engine = create_async_engine(
        settings.database_url_async,
        pool_pre_ping=True,
        poolclass=NullPool,
    )
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except (OSError, SQLAlchemyError) as exc:
        await engine.dispose()
        pytest.skip(f"PostgreSQL test database is unavailable: {exc}")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as connection:
        await connection.execute(delete(NotificationLog))
        await connection.execute(delete(OrderRating))
        await connection.execute(delete(SupportTicket))
        await connection.execute(delete(MembershipBenefitLog))
        await connection.execute(delete(CustomerMembership))
        await connection.execute(delete(MembershipPlan))
        await connection.execute(delete(DeliveryComplianceLog))
        await connection.execute(delete(CustomerKYC))
        await connection.execute(delete(DryDaySchedule))
        await connection.execute(delete(StateAlcoholRegulation))
        await connection.execute(delete(CouponUsage))
        await connection.execute(delete(Coupon))
        await connection.execute(delete(LoyaltyTransaction))
        await connection.execute(delete(LoyaltyAccount))
        await connection.execute(delete(TaxRate))
        await connection.execute(delete(TaxJurisdiction))
        await connection.execute(delete(PartyCartItem))
        await connection.execute(delete(PartyParticipant))
        await connection.execute(delete(PartySession))
        await connection.execute(delete(PartyPackItem))
        await connection.execute(delete(PartyPack))
        await connection.execute(delete(FulfillmentTaskItem))
        await connection.execute(delete(OrderFulfillmentTask))
        await connection.execute(delete(WarehouseBin))
        await connection.execute(delete(OrderLine))
        await connection.execute(delete(Order))
        await connection.execute(delete(CartItem))
        await connection.execute(delete(ShoppingCart))
        await connection.execute(delete(InventoryReservation))
        await connection.execute(delete(OutboxEvent))
    await engine.dispose()
