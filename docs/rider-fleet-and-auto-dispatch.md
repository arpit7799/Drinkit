# Real-Time Rider Fleet, GPS Pings & Auto-Dispatch

## Overview
Phase 22 implements Blinkit-style rider fleet location tracking and nearest-courier auto-dispatch (`app/modules/delivery/fleet.py`, `app/modules/delivery/router.py`).

## Features
- **Courier Registry & Live GPS Pings**: Couriers report live `(lat, lng)` and online status via `POST /api/v1/delivery/couriers/{id}/ping`.
- **Nearest Idle Rider Auto-Dispatch**: `POST /api/v1/delivery/orders/{order_id}/auto-dispatch` ranks idle active couriers by Haversine distance to the dark store/customer, assigns the nearest rider, sets a 10-minute `estimated_delivery_at`, and emits a `delivery.rider_assigned` outbox event.
- **Delivery Lifecycle Tracking**: `POST /api/v1/delivery/orders/{order_id}/status` transitions `assigned -> picked_up -> in_transit -> delivered` and emits outbox events for WebSocket subscribers.
