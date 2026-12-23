"""Unit tests for regulated and parody adult catalog models and schemas."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from app.models.catalog import Category, Product, RegulatedClass
from app.modules.catalog.schemas import CategoryResponse, ProductResponse


def test_regulated_class_enum_values() -> None:
    assert RegulatedClass.STANDARD.value == "standard"
    assert RegulatedClass.ALCOHOL.value == "alcohol"
    assert RegulatedClass.TOBACCO.value == "tobacco"
    assert RegulatedClass.CIGARETTES.value == "cigarettes"
    assert RegulatedClass.CIGARS.value == "cigars"
    assert RegulatedClass.PARODY_NOVELTY.value == "parody_novelty"


def test_category_and_product_regulated_fields() -> None:
    cat = Category(
        id=uuid4(),
        name="Parody Novelty Lab",
        slug="parody-novelty-lab",
        regulated_class=RegulatedClass.PARODY_NOVELTY.value,
        min_age_required=18,
        is_parody=True,
        is_active=True,
        sort_order=1,
    )
    cat_resp = CategoryResponse.model_validate(cat)
    assert cat_resp.regulated_class == "parody_novelty"
    assert cat_resp.min_age_required == 18
    assert cat_resp.is_parody is True

    prod = Product(
        id=uuid4(),
        name='Parody "Desi Ganja" Oregano Jar',
        slug="parody-desi-ganja-oregano",
        brand="Drinkit Prank Labs",
        description="Gag oregano jar",
        is_alcoholic=False,
        abv_percent=None,
        regulated_class=RegulatedClass.PARODY_NOVELTY.value,
        min_age_required=18,
        nicotine_mg=None,
        is_parody=True,
        parody_disclaimer="PRANK ITEM: Contains 100% culinary oregano.",
        is_active=True,
        categories=[cat],
        variants=[],
    )
    prod_resp = ProductResponse(
        id=prod.id,
        name=prod.name,
        slug=prod.slug,
        brand=prod.brand,
        description=prod.description,
        is_alcoholic=prod.is_alcoholic,
        abv_percent=prod.abv_percent,
        regulated_class=prod.regulated_class,
        min_age_required=prod.min_age_required,
        nicotine_mg=prod.nicotine_mg,
        is_parody=prod.is_parody,
        parody_disclaimer=prod.parody_disclaimer,
        is_active=prod.is_active,
        categories=[cat_resp],
        variants=[],
    )
    assert prod_resp.is_parody is True
    assert prod_resp.regulated_class == "parody_novelty"
    assert prod_resp.parody_disclaimer is not None


def test_tobacco_product_nicotine_attribute() -> None:
    prod = Product(
        name="Cohiba Robusto",
        slug="cohiba-robusto",
        is_alcoholic=False,
        abv_percent=None,
        regulated_class=RegulatedClass.CIGARS.value,
        min_age_required=18,
        nicotine_mg=Decimal("12.00"),
        is_parody=False,
    )
    assert prod.regulated_class == "cigars"
    assert prod.nicotine_mg == Decimal("12.00")
