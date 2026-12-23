"""Idempotent seed script for Drinkit's Whisky/Daru, Smokes, Cigars, Hangover & Ice storefront."""

from __future__ import annotations

import asyncio
from decimal import Decimal

from sqlalchemy import delete, select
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
            is_parody=False,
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
        is_parody=False,
        parody_disclaimer=None,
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
    """Remove old ganja/afeem items and seed whisky, smokes, cigars, hangover & ice catalog."""
    async with AsyncSessionFactory() as session:
        await session.execute(
            delete(Product).where(
                Product.slug.in_(
                    [
                        "parody-desi-ganja-oregano-prank",
                        "parody-royal-afeem-tea-resin-prank",
                    ]
                )
            )
        )
        await session.execute(delete(Category).where(Category.slug == "parody-novelty-lab"))
        await session.flush()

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

        cat_whisky = await _get_or_create_category(
            session,
            slug="spirits-whiskey",
            name="Whisky & Daru",
            description="21+ Scotch, Single Malt, Bourbon & Desi Classics",
            regulated_class=RegulatedClass.ALCOHOL,
            min_age_required=21,
            sort_order=1,
        )
        cat_beer = await _get_or_create_category(
            session,
            slug="beer-cold-brews",
            name="Beer & Breezers",
            description="21+ Chilled lagers, wheat beer & strong brews",
            regulated_class=RegulatedClass.ALCOHOL,
            min_age_required=21,
            sort_order=2,
        )
        cat_cigarettes = await _get_or_create_category(
            session,
            slug="cigarettes-smokes",
            name="Cigarettes & Smokes",
            description="18+ classic, menthol & slim packs",
            regulated_class=RegulatedClass.CIGARETTES,
            min_age_required=18,
            sort_order=3,
        )
        cat_cigars = await _get_or_create_category(
            session,
            slug="cigars-lounge",
            name="Cigars & Lounge",
            description="18+ hand-rolled Cuban & Dominican cigars",
            regulated_class=RegulatedClass.CIGARS,
            min_age_required=18,
            sort_order=4,
        )
        cat_tobacco = await _get_or_create_category(
            session,
            slug="tobacco-rolling",
            name="Tobacco & Rolling",
            description="18+ rolling tobacco, papers & filters",
            regulated_class=RegulatedClass.TOBACCO,
            min_age_required=18,
            sort_order=5,
        )
        cat_hangover = await _get_or_create_category(
            session,
            slug="hangover-recovery",
            name="Hangover Relief",
            description="PartySmart, Morning Fresh, ORS & electrolytes",
            regulated_class=RegulatedClass.STANDARD,
            min_age_required=0,
            sort_order=6,
        )
        cat_ice_mixers = await _get_or_create_category(
            session,
            slug="mixers-ice",
            name="Ice Bags & Mixers",
            description="2kg crystal ice bags, tonic, soda & energy drinks",
            regulated_class=RegulatedClass.STANDARD,
            min_age_required=0,
            sort_order=7,
        )
        cat_snacks = await _get_or_create_category(
            session,
            slug="chakhna-party-cups",
            name="Chakhna & Cups",
            description="Masala peanuts, party cups & windproof lighters",
            regulated_class=RegulatedClass.STANDARD,
            min_age_required=0,
            sort_order=8,
        )

        whisky_items = [
            (
                "jameson-irish-whiskey-750",
                "Jameson Irish Whiskey",
                "Jameson",
                "Triple distilled smooth Irish whiskey.",
                "DRK-ALC-JAM-750",
                "750 ml Bottle",
                249000,
                "40.0",
            ),
            (
                "johnnie-walker-black-750",
                "Johnnie Walker Black Label",
                "Johnnie Walker",
                "12-year-old blended Scotch whisky.",
                "DRK-ALC-JWB-750",
                "750 ml Bottle",
                365000,
                "40.0",
            ),
            (
                "glenfiddich-12-single-malt",
                "Glenfiddich 12 Year Single Malt",
                "Glenfiddich",
                "Fruity Speyside single malt Scotch.",
                "DRK-ALC-GLF-750",
                "750 ml Bottle",
                540000,
                "40.0",
            ),
            (
                "jack-daniels-old-no7",
                "Jack Daniel's Old No. 7",
                "Jack Daniel's",
                "Charcoal-mellowed Tennessee whiskey.",
                "DRK-ALC-JDO-750",
                "750 ml Bottle",
                329000,
                "40.0",
            ),
            (
                "chivas-regal-12-750",
                "Chivas Regal 12 Year Scotch",
                "Chivas Regal",
                "Rich and smooth blended Scotch.",
                "DRK-ALC-CHV-750",
                "750 ml Bottle",
                349000,
                "40.0",
            ),
            (
                "royal-stag-deluxe-750",
                "Royal Stag Deluxe Whisky",
                "Royal Stag",
                "Classic Indian grain & Scotch malt blend.",
                "DRK-ALC-RST-750",
                "750 ml Bottle",
                82000,
                "42.8",
            ),
            (
                "blenders-pride-rare-750",
                "Blenders Pride Rare Premium",
                "Blenders Pride",
                "Smooth Indian whisky with Scotch malts.",
                "DRK-ALC-BLP-750",
                "750 ml Bottle",
                105000,
                "42.8",
            ),
            (
                "old-monk-xxx-rum-750",
                "Old Monk XXX Dark Rum",
                "Old Monk",
                "Iconic 7-year blended dark vanilla rum.",
                "DRK-ALC-OLM-750",
                "750 ml Bottle",
                65000,
                "42.8",
            ),
            (
                "paul-john-brilliance-750",
                "Paul John Brilliance Single Malt",
                "Paul John",
                "Award-winning Goan Indian single malt.",
                "DRK-ALC-PJB-750",
                "750 ml Bottle",
                380000,
                "46.0",
            ),
            (
                "absolut-vodka-750",
                "Absolut Classic Vodka",
                "Absolut",
                "Pure Swedish winter wheat vodka.",
                "DRK-ALC-ABS-750",
                "750 ml Bottle",
                195000,
                "40.0",
            ),
        ]
        for slug, name, brand, desc, sku, vname, price, abv in whisky_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_whisky,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("750"),
                qty_unit="ml",
                price_minor=price,
                location_id=location.id,
                is_alcoholic=True,
                abv_percent=Decimal(abv),
                regulated_class=RegulatedClass.ALCOHOL,
                min_age_required=21,
            )

        beer_items = [
            (
                "kingfisher-ultra-6pack",
                "Kingfisher Ultra Lager",
                "Kingfisher",
                "Crisp light lager 6-pack.",
                "DRK-BER-KFU-06",
                "6 x 330 ml",
                84000,
                "4.8",
            ),
            (
                "budweiser-magnum-4pack",
                "Budweiser Magnum Strong",
                "Budweiser",
                "Rich strong lager cans.",
                "DRK-BER-BUD-04",
                "4 x 500 ml",
                78000,
                "6.5",
            ),
            (
                "corona-extra-6pack",
                "Corona Extra Beer",
                "Corona",
                "Chilled Mexican lager with lime vibe.",
                "DRK-BER-COR-06",
                "6 x 330 ml",
                132000,
                "4.5",
            ),
            (
                "bira-91-white-6pack",
                "Bira 91 White Wheat",
                "Bira 91",
                "Refreshing low-bitterness wheat beer.",
                "DRK-BER-BIR-06",
                "6 x 330 ml",
                96000,
                "4.9",
            ),
        ]
        for slug, name, brand, desc, sku, vname, price, abv in beer_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_beer,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("1980"),
                qty_unit="ml",
                price_minor=price,
                location_id=location.id,
                is_alcoholic=True,
                abv_percent=Decimal(abv),
                regulated_class=RegulatedClass.ALCOHOL,
                min_age_required=21,
            )

        cig_items = [
            (
                "marlboro-gold-pack-20",
                "Marlboro Gold Advance",
                "Marlboro",
                "Smooth Virginia blend pack of 20.",
                "DRK-CIG-MAR-20",
                "Pack of 20",
                34000,
                "0.6",
            ),
            (
                "marlboro-red-classic-20",
                "Marlboro Red Classic",
                "Marlboro",
                "Full-bodied classic red pack of 20.",
                "DRK-CIG-MRD-20",
                "Pack of 20",
                34000,
                "0.8",
            ),
            (
                "classic-milds-pack-20",
                "Classic Milds King Size",
                "Classic",
                "Balanced smooth Indian classic.",
                "DRK-CIG-CLM-20",
                "Pack of 20",
                33000,
                "0.5",
            ),
            (
                "classic-ice-burst-20",
                "Classic Ice Burst Menthol",
                "Classic",
                "Crushable menthol capsule pack.",
                "DRK-CIG-CIB-20",
                "Pack of 20",
                35000,
                "0.6",
            ),
            (
                "dunhill-switch-20",
                "Dunhill Switch Capsule",
                "Dunhill",
                "Premium crisp switch capsule cigarettes.",
                "DRK-CIG-DNS-20",
                "Pack of 20",
                38000,
                "0.6",
            ),
            (
                "esse-lights-slim-20",
                "Esse Lights Super Slim",
                "Esse",
                "Ultra-slim smooth cigarettes.",
                "DRK-CIG-ESS-20",
                "Pack of 20",
                30000,
                "0.4",
            ),
        ]
        for slug, name, brand, desc, sku, vname, price, nic in cig_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_cigarettes,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("20"),
                qty_unit="sticks",
                price_minor=price,
                location_id=location.id,
                regulated_class=RegulatedClass.CIGARETTES,
                min_age_required=18,
                nicotine_mg=Decimal(nic),
            )

        cigar_items = [
            (
                "cohiba-robusto-single-cigar",
                "Cohiba Robusto Reserve",
                "Cohiba",
                "Hand-rolled humidor-stored Cuban cigar.",
                "DRK-CGR-COH-01",
                "Single Tube",
                185000,
                "12.0",
            ),
            (
                "montecristo-no2-torpedo",
                "Montecristo No. 2 Torpedo",
                "Montecristo",
                "Iconic spicy-cedar torpedo cigar.",
                "DRK-CGR-MON-01",
                "Single Cigar",
                210000,
                "14.0",
            ),
            (
                "romeo-julieta-churchill",
                "Romeo y Julieta Churchill",
                "Romeo y Julieta",
                "Medium-bodied aromatic Churchill.",
                "DRK-CGR-RYJ-01",
                "Single Tube",
                165000,
                "11.5",
            ),
            (
                "davidoff-grand-cru-3pack",
                "Davidoff Grand Cru No. 2",
                "Davidoff",
                "Creamy Dominican luxury 3-pack.",
                "DRK-CGR-DAV-03",
                "Pack of 3",
                480000,
                "10.0",
            ),
            (
                "cafe-creme-cigarillos-10",
                "Cafe Creme Mini Cigarillos",
                "Cafe Creme",
                "Smooth coffee-hint mini cigarillos.",
                "DRK-CGR-CAF-10",
                "Tin of 10",
                65000,
                "5.5",
            ),
        ]
        for slug, name, brand, desc, sku, vname, price, nic in cigar_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_cigars,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("1"),
                qty_unit="pack",
                price_minor=price,
                location_id=location.id,
                regulated_class=RegulatedClass.CIGARS,
                min_age_required=18,
                nicotine_mg=Decimal(nic),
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
            slug="raw-classic-rolling-papers-tips",
            name="RAW Classic Papers + Tips",
            brand="RAW",
            description="Unbleached king-size rolling papers with filter tips.",
            category=cat_tobacco,
            sku="DRK-TOB-RAW-32",
            variant_name="32 Leaves + Tips",
            qty_value=Decimal("32"),
            qty_unit="leaves",
            price_minor=15000,
            location_id=location.id,
            regulated_class=RegulatedClass.TOBACCO,
            min_age_required=18,
        )

        hangover_items = [
            (
                "partysmart-hangover-capsules",
                "Himalaya PartySmart Capsules",
                "PartySmart",
                "Herbal hangover prevention capsules.",
                "DRK-HNG-PSM-05",
                "Pack of 5",
                12000,
            ),
            (
                "morning-fresh-hangover-shot",
                "Morning Fresh Hangover Shot",
                "Morning Fresh",
                "Vitamin C & mulberry hangover recovery shot.",
                "DRK-HNG-MFR-60",
                "60 ml Bottle",
                9900,
            ),
            (
                "liquid-iv-electrolyte-sticks",
                "Liquid I.V. Hydration Multiplier",
                "Liquid I.V.",
                "Rapid cellular rehydration electrolyte mix.",
                "DRK-HNG-LIV-06",
                "6 Sticks",
                45000,
            ),
            (
                "ors-lemon-rehydration-4pack",
                "Electral ORS Lemon Drink",
                "Electral",
                "Instant hydration & nausea relief.",
                "DRK-HNG-ORS-04",
                "4 x 200 ml",
                14000,
            ),
            (
                "fastup-reload-effervescent",
                "Fast&Up Reload Hydration Tabs",
                "Fast&Up",
                "Effervescent electrolyte & B12 tablets.",
                "DRK-HNG-FST-20",
                "Tube of 20",
                29500,
            ),
        ]
        for slug, name, brand, desc, sku, vname, price in hangover_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_hangover,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("1"),
                qty_unit="pack",
                price_minor=price,
                location_id=location.id,
                regulated_class=RegulatedClass.STANDARD,
                min_age_required=0,
            )

        ice_mixer_items = [
            (
                "crystal-party-ice-bag-2kg",
                "Crystal Party Ice Cubes Bag",
                "Drinkit Ice",
                "Food-grade RO purified crystal ice cubes.",
                "DRK-ICE-CRY-2K",
                "2 kg Bag",
                9900,
            ),
            (
                "jumbo-whisky-ice-spheres-1kg",
                "Jumbo Whisky Ice Spheres",
                "Drinkit Ice",
                "Slow-melting cocktail ice spheres.",
                "DRK-ICE-SPH-1K",
                "1 kg Pack",
                14900,
            ),
            (
                "schweppes-tonic-6pack",
                "Schweppes Indian Tonic Water",
                "Schweppes",
                "Crisp quinine tonic water.",
                "DRK-MIX-SCH-06",
                "6 x 300 ml",
                36000,
            ),
            (
                "bisleri-club-soda-6pack",
                "Bisleri Club Soda",
                "Bisleri",
                "Extra fizzy sparkling club soda.",
                "DRK-MIX-BIS-06",
                "6 x 750 ml",
                15000,
            ),
            (
                "red-bull-energy-4pack",
                "Red Bull Energy Drink",
                "Red Bull",
                "Chilled energy cans for late-night mixers.",
                "DRK-MIX-RDB-04",
                "4 x 250 ml",
                48000,
            ),
        ]
        for slug, name, brand, desc, sku, vname, price in ice_mixer_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_ice_mixers,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("1"),
                qty_unit="pack",
                price_minor=price,
                location_id=location.id,
                regulated_class=RegulatedClass.STANDARD,
                min_age_required=0,
            )

        snack_items = [
            (
                "haldirams-masala-peanuts-200g",
                "Haldiram's Masala Peanuts",
                "Haldiram's",
                "Spicy crispy bar chakhna.",
                "DRK-SNK-HMP-200",
                "200 g Pack",
                6500,
            ),
            (
                "windproof-metal-lighter",
                "Windproof Jet Flame Lighter",
                "Drinkit Gear",
                "Refillable matte black cigar & smoke lighter.",
                "DRK-ACC-LGT-01",
                "1 Unit",
                24900,
            ),
            (
                "party-red-cups-25pack",
                "Party Red Cups & Stirrers",
                "Drinkit Gear",
                "Heavy-duty 16oz party cups.",
                "DRK-ACC-CUP-25",
                "Pack of 25",
                19900,
            ),
        ]
        for slug, name, brand, desc, sku, vname, price in snack_items:
            await _get_or_create_product(
                session,
                slug=slug,
                name=name,
                brand=brand,
                description=desc,
                category=cat_snacks,
                sku=sku,
                variant_name=vname,
                qty_value=Decimal("1"),
                qty_unit="pack",
                price_minor=price,
                location_id=location.id,
                regulated_class=RegulatedClass.STANDARD,
                min_age_required=0,
            )

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_prank_storefront())
