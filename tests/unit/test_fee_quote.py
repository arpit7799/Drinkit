"""Unit tests for dynamic fee quote and cart nudge schemas."""

from __future__ import annotations

from app.modules.pricing.fees import FeeQuote


def test_fee_quote_model_fields() -> None:
    quote = FeeQuote(
        subtotal_minor=25000,
        base_delivery_fee_minor=2900,
        small_cart_fee_minor=0,
        handling_fee_minor=400,
        surge_fee_minor=1500,
        surge_reason="Weather surge",
        vip_delivery_waived_minor=2900,
        effective_delivery_fee_minor=0,
        total_fees_minor=1900,
        nudge_message="You saved ₹29 with Drinkit VIP!",
    )
    assert quote.effective_delivery_fee_minor == 0
    assert quote.total_fees_minor == 1900
    assert quote.surge_reason == "Weather surge"
