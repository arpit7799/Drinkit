# Dynamic Surge Pricing, Handling Fees & Cart Nudges

## Overview
Phase 21 adds Blinkit-style dynamic fee calculation and cart incentive nudges (`app/modules/pricing/fees.py`).

## Fee Breakdown
- **Base Delivery Fee**: ₹29.00 (`2900` minor units), waived for Drinkit VIP members meeting the tier threshold.
- **Small Cart Fee**: ₹20.00 (`2000` minor units) when `0 < subtotal < ₹99.00`.
- **Handling Fee**: ₹4.00 (`400` minor units) per active order.
- **Dynamic Surge Fees**:
  - Late-night dispatch (`23:00–05:00 UTC`): +₹15.00
  - Weather / rain surge (`is_rain_surge=true`): +₹15.00
  - High dark-store demand (`>= 6` active picking/packing tasks): +₹10.00
- **Smart Cart Nudges**: Live contextual messages prompting users to unlock free VIP delivery or avoid the small-cart fee.

## Endpoints
- `GET /api/v1/catalog/fees/quote?subtotal_minor=...&postal_code=...&is_rain_surge=false`
- `GET /api/v1/cart/quote?postal_code=...&is_rain_surge=false` (authenticated)
