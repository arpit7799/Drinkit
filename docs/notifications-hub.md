# Notification Hub & Event-Driven Outbox Consumer

## Overview
Phase 24 adds multi-channel notification templating, persistence (`notification_logs`), and idempotent outbox event consumption (`app/modules/notifications`).

## Endpoints
- `POST /api/v1/notifications/sync-outbox`: Materializes notifications for `order.created`, `delivery.rider_assigned`, `delivery.in_transit`, `delivery.delivered`, and `support.ticket_created` outbox events without duplicates.
- `GET /api/v1/notifications`: Lists recent notifications for the authenticated customer.
