"""Unit tests for support ticket and order rating schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.modules.support.schemas import OrderRatingRequest, ReportIssueRequest


def test_support_schemas_validation() -> None:
    req = ReportIssueRequest(
        issue_type="missing_item",
        description="Missing tonic water 6-pack",
        auto_refund=True,
    )
    assert req.issue_type == "missing_item"

    with pytest.raises(ValidationError):
        ReportIssueRequest(issue_type="invalid_type", description="Bad issue")

    rating = OrderRatingRequest(
        order_score=5,
        packing_score=5,
        rider_score=5,
        tip_minor=2000,
        comment="Super fast 9-minute delivery!",
    )
    assert rating.tip_minor == 2000

    with pytest.raises(ValidationError):
        OrderRatingRequest(order_score=6, packing_score=5, rider_score=5)
