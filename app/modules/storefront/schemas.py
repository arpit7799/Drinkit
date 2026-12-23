"""Pydantic schemas for hyperlocal ETA and Blinkit-style storefront merchandising."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.catalog.schemas import CategoryResponse


class StorefrontETAResponse(BaseModel):
    """Real-time hyperlocal delivery ETA for a customer postal code."""

    serviceable: bool
    postal_code: str
    dark_store_id: UUID | None = None
    dark_store_code: str | None = None
    dark_store_name: str | None = None
    eta_minutes: int = Field(ge=0)
    eta_label: str
    active_queue_tasks: int = 0
    available_couriers: int = 0
    is_late_night: bool = False
    surge_reason: str | None = None


class StorefrontBanner(BaseModel):
    """Hero merchandising banner on the Blinkit-style home screen."""

    id: str
    title: str
    subtitle: str
    badge: str
    cta_category_slug: str | None = None
    theme_color: str


class StorefrontProductCard(BaseModel):
    """Compact product + default variant card with live dark-store price & stock."""

    product_id: UUID
    variant_id: UUID
    sku: str
    name: str
    slug: str
    brand: str | None
    variant_name: str
    price_minor: int | None
    currency_code: str = "INR"
    in_stock: bool
    stock_quantity: Decimal = Decimal("0")
    is_alcoholic: bool
    regulated_class: str
    min_age_required: int
    is_parody: bool
    parody_disclaimer: str | None = None


class StorefrontSection(BaseModel):
    """A horizontal carousel / grid section on the storefront home screen."""

    key: str
    title: str
    subtitle: str
    items: list[StorefrontProductCard] = Field(default_factory=list)


class StorefrontHomeResponse(BaseModel):
    """Complete hyperlocal Blinkit-style home feed for a delivery postal code."""

    eta: StorefrontETAResponse
    banners: list[StorefrontBanner] = Field(default_factory=list)
    categories: list[CategoryResponse] = Field(default_factory=list)
    sections: list[StorefrontSection] = Field(default_factory=list)
