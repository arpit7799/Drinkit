# Post-Order Support, Instant Refunds & Ratings

## Overview
Phase 23 implements Blinkit-style 1-tap post-order issue resolution and customer ratings/tipping (`app/modules/support`).

## Endpoints
- `POST /api/v1/support/orders/{order_id}/issues`: Report missing/damaged/wrong/spilled items; `auto_refund=true` triggers an immediate instant refund + Liver Points credit and emits `support.ticket_created`.
- `GET /api/v1/support/tickets`: List the authenticated customer's support tickets.
- `POST /api/v1/support/orders/{order_id}/rate`: Submit 1–5 ratings for order, dark-store packing, and rider, plus an optional rider tip (`tip_minor`).
