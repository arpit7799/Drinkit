"""Pydantic schemas for post-order support tickets, instant refunds, ratings, and tipping."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReportIssueRequest(BaseModel):
    order_line_id: UUID | None = None
    issue_type: str = Field(
        pattern="^(missing_item|damaged_item|wrong_item|spilled_drink|late_delivery|other)$"
    )
    description: str = Field(min_length=3, max_length=500)
    auto_refund: bool = True


class SupportTicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    customer_id: UUID
    order_line_id: UUID | None
    issue_type: str
    description: str
    resolution_status: str
    refund_amount_minor: int
    loyalty_points_credited: int
    created_at: datetime


class OrderRatingRequest(BaseModel):
    order_score: int = Field(ge=1, le=5)
    packing_score: int = Field(ge=1, le=5)
    rider_score: int = Field(ge=1, le=5)
    tip_minor: int = Field(default=0, ge=0, le=500000)
    comment: str | None = Field(default=None, max_length=500)


class OrderRatingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    customer_id: UUID
    courier_id: UUID | None
    order_score: int
    packing_score: int
    rider_score: int
    tip_minor: int
    comment: str | None
    created_at: datetime
