"""FastAPI routes for the dark-store ops control tower."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.modules.admin.schemas import ControlTowerOverviewResponse
from app.modules.admin.service import get_control_tower_overview
from app.modules.auth.dependencies import get_current_user

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/control-tower", response_model=ControlTowerOverviewResponse)
async def control_tower_overview(
    low_stock_threshold: Decimal = Query(default=Decimal("10"), ge=0),
    session: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ControlTowerOverviewResponse:
    """Return real-time dark-store ops, fleet, VIP, and low-stock KPIs."""
    return await get_control_tower_overview(session, low_stock_threshold=low_stock_threshold)
