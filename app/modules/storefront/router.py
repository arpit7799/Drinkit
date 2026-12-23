"""FastAPI routes for hyperlocal ETA and Blinkit-style storefront home feed."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.storefront.schemas import StorefrontETAResponse, StorefrontHomeResponse
from app.modules.storefront.service import calculate_hyperlocal_eta, get_storefront_home

router = APIRouter(prefix="/storefront", tags=["storefront"])


@router.get("/eta", response_model=StorefrontETAResponse)
async def storefront_eta(
    postal_code: str = Query(min_length=3, max_length=20),
    session: AsyncSession = Depends(get_db),
) -> StorefrontETAResponse:
    """Return live hyperlocal delivery ETA for a postal code."""
    return await calculate_hyperlocal_eta(session, postal_code=postal_code)


@router.get("/home", response_model=StorefrontHomeResponse)
async def storefront_home(
    postal_code: str = Query(min_length=3, max_length=20),
    session: AsyncSession = Depends(get_db),
) -> StorefrontHomeResponse:
    """Return hyperlocal Blinkit-style storefront home feed (banners, categories, sections)."""
    return await get_storefront_home(session, postal_code=postal_code)
