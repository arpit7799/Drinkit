# Hyperlocal 10-Minute ETA & Storefront Merchandising

## Overview
Phase 20 introduces Blinkit-style hyperlocal ETA calculation and home-screen merchandising (`app/modules/storefront`).

## Endpoints
- `GET /api/v1/storefront/eta?postal_code=400001`:
  - Resolves the nearest active dark store for the postal code.
  - Calculates live ETA from base dispatch time (8 mins), active dark-store picking/packing queue depth, available active couriers, and late-night hours (23:00–05:00 UTC).
  - Returns `"Delivery in X mins"` or an unserviceable status.
- `GET /api/v1/storefront/home?postal_code=400001`:
  - Returns the live ETA, hero banners, active categories, and curated product carousels (`chilled_drinks_and_smokes`, `parody_prank_lab`, `mixers_and_ice`) enriched with local dark-store stock and prices.
