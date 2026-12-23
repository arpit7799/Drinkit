# Regulated & Parody Adult Catalog + Compliance Rules

## Overview
Phase 19 extends Drinkit's catalog and compliance engine to support age-restricted adult categories (Alcohol, Tobacco, Cigarettes, Cigars) alongside clearly flagged **Parody Novelty** items (`is_parody = true`) for prank/comedy storefronts.

## Catalog Extensions (`app/models/catalog.py`)
- **`RegulatedClass`**: `standard`, `alcohol`, `tobacco`, `cigarettes`, `cigars`, `parody_novelty`
- **`Category` & `Product` fields**:
  - `regulated_class`: Regulatory classification string
  - `min_age_required`: Minimum age threshold (0–30; e.g., 18+ for tobacco/parody, 21+ for alcohol)
  - `nicotine_mg`: Optional nicotine content metadata
  - `is_parody` & `parody_disclaimer`: Explicit prank/gag item metadata
- **API Filtering**: `GET /api/v1/catalog/products` supports `?regulated_class=...` and `?is_parody=true|false`.

## Generalized Compliance (`app/modules/compliance/service.py`)
- `verify_regulated_items_compliance()` enforces:
  1. Full state alcohol compliance (KYC, state LDA, dry days, operating hours, volume cap) for `alcohol` items.
  2. Verified 18+ (or `product.min_age_required`) KYC check for `tobacco`, `cigarettes`, `cigars`, and `parody_novelty` items (`KYCRequiredForRegulatedItem` / `UnderageRegulatedPurchase`).
  3. Automatic `DeliveryComplianceLog` creation with a 6-digit doorstep handover OTP for any regulated order.

## Seed Script
Run `./drinkit_env/bin/python -m scripts.seed_prank_catalog` to idempotently populate dark store `MUM-CENTRAL-01`, postal codes `400001`/`400050`, and sample alcohol, tobacco, cigarette, cigar, parody novelty, and mixer products.
