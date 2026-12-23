"""Idempotent seed script for Drinkit's Blinkit-style prank/parody adult storefront."""

from __future__ import annotations

import asyncio
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionFactory
from app.models.address import FulfillmentCoverage
from app.models.catalog import Category, Product, ProductVariant, RegulatedClass
from app.models.inventory import FulfillmentLocation, InventoryBalance
from app.modules.pricing.service import set_variant_price


async def _get_or_create_category(
    session: AsyncSession,
    *,
    slug: str,
    name: str,
    description: str,
    regulated_class: RegulatedClass,
    min_age_required: int,
    is_parody: bool,
    sort_order: int,
) -> Category:
    cat = await session.scalar(select(Category).where(Category.slug == slug))
    if cat is None:
        cat = Category(
            slug=slug,
            name=name,
            description=description,
            regulated_class=regulated_class.value,
            min_age_required=min_age_required,
            is_parody=is_parody,
            sort_order=sort_order,
            is_active=True,
        )
        session.add(cat)
        await session.flush()
    return cat


async def _get_or_create_product(
    session: AsyncSession,
    *,
    slug: str,
    name: str,
    brand: str,
    description: str,
    category: Category,
    sku: str,
    variant_name: str,
    qty_value: Decimal,
    qty_unit: str,
    price_minor: int,
    location_id,
    is_alcoholic: bool = False,
    abv_percent: Decimal | None = None,
    regulated_class: RegulatedClass = RegulatedClass.STANDARD,
    min_age_required: int = 0,
    nicotine_mg: Decimal | None = None,
    is_parody: bool = False,
    parody_disclaimer: str | None = None,
) -> None:
    prod = await session.scalar(select(Product).where(Product.slug == slug))
    if prod is not None:
        return

    prod = Product(
        name=name,
        slug=slug,
        brand=brand,
        description=description,
        is_alcoholic=is_alcoholic,
        abv_percent=abv_percent,
        regulated_class=regulated_class.value,
        min_age_required=min_age_required,
        nicotine_mg=nicotine_mg,
        is_parody=is_parody,
        parody_disclaimer=parody_disclaimer,
        is_active=True,
        categories=[category],
    )
    session.add(prod)
    await session.flush()

    variant = ProductVariant(
        product_id=prod.id,
        sku=sku,
        name=variant_name,
        quantity_value=qty_value,
        quantity_unit=qty_unit,
        barcode=f"890{abs(hash(sku)) % 10**10:010d}",
        is_active=True,
    )
    session.add(variant)
    await session.flush()

    await set_variant_price(
        session,
        variant_id=variant.id,
        currency_code="INR",
        amount_minor=price_minor,
    )

    session.add(
        InventoryBalance(
            location_id=location_id,
            variant_id=variant.id,
            on_hand_quantity=Decimal("100"),
            reserved_quantity=Decimal("0"),
        )
    )


async def seed_prank_storefront() -> None:
    """Seed dark store, coverage, categories, and prank/parody adult catalog."""
    async with AsyncSessionFactory() as session:
        location = await session.scalar(
            select(FulfillmentLocation).where(FulfillmentLocation.code == "MUM-CENTRAL-01")
        )
        if location is None:
            location = FulfillmentLocation(
                code="MUM-CENTRAL-01",
                name="Mumbai Central Dark Store #1",
                is_active=True,
            )
            session.add(location)
            await session.flush()

        for postal in ("400001", "400050"):
            cov = await session.scalar(
                select(FulfillmentCoverage).where(
                    FulfillmentCoverage.location_id == location.id,
                    FulfillmentCoverage.postal_code == postal,
                )
            )
            if cov is None:
                session.add(
                    FulfillmentCoverage(
                        location_id=location.id,
                        postal_code=postal,
                        priority=1,
                        is_active=True,
                    )
                )

        cat_spirits = await _get_or_create_category(
            session,
            slug="spirits-whiskey",
            name="Spirits & Whiskey",
            description="21+ chilled spirits and single malts",
            regulated_class=RegulatedClass.ALCOHOL,
            min_age_required=21,
            is_parody=False,
            sort_order=1,
        )
        cat_cigarettes = await _get_or_create_category(
            session,
            slug="cigarettes-smokes",
            name="Cigarettes & Smokes",
            description="18+ classic & menthol packs",
            regulated_class=RegulatedClass.CIGARETTES,
            min_age_required=18,
            is_parody=False,
            sort_order=2,
        )
        cat_cigars = await _get_or_create_category(
            session,
            slug="cigars-lounge",
            name="Cigars & Lounge",
            description="18+ hand-rolled cigars and cigarillos",
            regulated_class=RegulatedClass.CIGARS,
            min_age_required=18,
            is_parody=False,
            sort_order=3,
        )
        cat_tobacco = await _get_or_create_category(
            session,
            slug="tobacco-rolling",
            name="Tobacco & Rolling",
            description="18+ rolling tobacco, papers, and accessories",
            regulated_class=RegulatedClass.TOBACCO,
            min_age_required=18,
            is_parody=False,
            sort_order=4,
        )
        cat_parody = await _get_or_create_category(
            session,
            slug="parody-novelty-lab",
            name="Parody Novelty Lab (Prank)",
            description="Fictional gag & prank novelty items — 100% parody",
            regulated_class=RegulatedClass.PARODY_NOVELTY,
            min_age_required=18,
            is_parody=True,
            sort_order=5,
        )
        cat_mixers = await _get_or_create_category(
            session,
            slug="mixers-ice",
            name="Mixers & Party Ice",
            description="Tonic water, ginger ale, and crystal party ice",
            regulated_class=RegulatedClass.STANDARD,
            min_age_required=0,
            is_parody=False,
            sort_order=6,
        )

        await _get_or_create_product(
            session,
            slug="jameson-irish-whiskey-750",
            name="Jameson Irish Whiskey",
            brand="Jameson",
            description="Triple distilled smooth Irish whiskey.",
            category=cat_spirits,
            sku="DRK-ALC-JAM-750",
            variant_name="750 ml Bottle",
            qty_value=Decimal("750"),
            qty_unit="ml",
            price_minor=249000,
            location_id=location.id,
            is_alcoholic=True,
            abv_percent=Decimal("40.0"),
            regulated_class=RegulatedClass.ALCOHOL,
            min_age_required=21,
        )
        await _get_or_create_product(
            session,
            slug="marlboro-gold-pack-20",
            name="Marlboro Gold Advance",
            brand="Marlboro",
            description="Smooth Virginia blend pack of 20.",
            category=cat_cigarettes,
            sku="DRK-CIG-MAR-20",
            variant_name="Pack of 20",
            qty_value=Decimal("20"),
            qty_unit="sticks",
            price_minor=34000,
            location_id=location.id,
            regulated_class=RegulatedClass.CIGARETTES,
            min_age_required=18,
            nicotine_mg=Decimal("0.6"),
        )
        await _get_or_create_product(
            session,
            slug="cohiba-robusto-single-cigar",
            name="Cohiba Robusto Reserve",
            brand="Cohiba",
            description="Hand-rolled humidor-stored cigar.",
            category=cat_cigars,
            sku="DRK-CGR-COH-01",
            variant_name="Single Tube",
            qty_value=Decimal("1"),
            qty_unit="cigar",
            price_minor=185000,
            location_id=location.id,
            regulated_class=RegulatedClass.CIGARS,
            min_age_required=18,
            nicotine_mg=Decimal("12.0"),
        )
        await _get_or_create_product(
            session,
            slug="golden-virginia-rolling-pouch",
            name="Golden Virginia Rolling Pouch",
            brand="Golden Virginia",
            description="Classic hand-rolling tobacco pouch with papers.",
            category=cat_tobacco,
            sku="DRK-TOB-GV-50",
            variant_name="50g Pouch",
            qty_value=Decimal("50"),
            qty_unit="g",
            price_minor=95000,
            location_id=location.id,
            regulated_class=RegulatedClass.TOBACCO,
            min_age_required=18,
            nicotine_mg=Decimal("8.5"),
        )
        await _get_or_create_product(
            session,
            slug="parody-desi-ganja-oregano-prank",
            name='Parody "Desi Ganja" Oregano Jar',
            brand="Drinkit Prank Labs",
            description="100% kitchen oregano in a hilarious prank stash jar.",
            category=cat_parody,
            sku="DRK-PRK-GNJ-25",
            variant_name="25g Gag Jar",
            qty_value=Decimal("25"),
            qty_unit="g",
            price_minor=42000,
            location_id=location.id,
            regulated_class=RegulatedClass.PARODY_NOVELTY,
            min_age_required=18,
            is_parody=True,
            parody_disclaimer=(
                "PRANK ITEM: Contains 100% culinary oregano for comedy/gag gifting only."
            ),
        )
        await _get_or_create_product(
            session,
            slug="parody-royal-afeem-tea-resin-prank",
            name='Parody "Royal Afeem" Assam Tea Resin',
            brand="Drinkit Prank Labs",
            description="Concentrated black Assam tea extract in a novelty prank tin.",
            category=cat_parody,
            sku="DRK-PRK-AFM-15",
            variant_name="15g Gag Tin",
            qty_value=Decimal("15"),
            qty_unit="g",
            price_minor=69000,
            location_id=location.id,
            regulated_class=RegulatedClass.PARODY_NOVELTY,
            min_age_required=18,
            is_parody=True,
            parody_disclaimer="PRANK ITEM: Contains 100% concentrated Assam black tea extract.",
        )
        await _get_or_create_product(
            session,
            slug="schweppes-tonic-6pack",
            name="Schweppes Indian Tonic Water",
            brand="Schweppes",
            description="Crisp quinine tonic water.",
            category=cat_mixers,
            sku="DRK-MIX-SCH-06",
            variant_name="6 x 300ml Cans",
            qty_value=Decimal("1800"),
            qty_unit="ml",
            price_minor=36000,
            location_id=location.id,
            regulated_class=RegulatedClass.STANDARD,
            min_age_required=0,
        )

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_prank_storefront())
