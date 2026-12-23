"""Unit tests for Haversine distance and fleet dispatch helpers."""

from __future__ import annotations

from app.modules.delivery.fleet import haversine_km


def test_haversine_distance_calculation() -> None:
    # Same point -> 0 km
    assert haversine_km(19.0760, 72.8777, 19.0760, 72.8777) == 0.0

    # Mumbai (19.0760, 72.8777) to Bandra (19.0596, 72.8295) is ~5.38 km
    dist = haversine_km(19.0760, 72.8777, 19.0596, 72.8295)
    assert 5.0 < dist < 6.0
