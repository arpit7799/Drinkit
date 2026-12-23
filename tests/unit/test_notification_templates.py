"""Unit tests for notification template rendering."""

from __future__ import annotations

from app.modules.notifications.service import render_notification_template


def test_notification_template_rendering() -> None:
    title, body = render_notification_template("order.created", {"total_minor": 49900})
    assert "Order Confirmed" in title
    assert "499.00" in body

    r_title, r_body = render_notification_template(
        "delivery.rider_assigned", {"courier_name": "Vikram"}
    )
    assert "Rider Assigned" in r_title
    assert "Vikram" in r_body

    s_title, s_body = render_notification_template(
        "support.ticket_created",
        {"resolution_status": "instant_refunded", "refund_amount_minor": 3500},
    )
    assert "Instant Refund" in s_title
    assert "35.00" in s_body
