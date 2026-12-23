"""FastAPI routes for post-order support, instant refunds, ratings, and tipping."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.modules.auth.dependencies import get_current_user
from app.modules.support.schemas import (
    OrderRatingRequest,
    OrderRatingResponse,
    ReportIssueRequest,
    SupportTicketResponse,
)
from app.modules.support.service import (
    list_customer_tickets,
    report_order_issue,
    submit_order_rating_and_tip,
)

router = APIRouter(prefix="/support", tags=["support"])


@router.post(
    "/orders/{order_id}/issues",
    response_model=SupportTicketResponse,
    status_code=status.HTTP_201_CREATED,
)
async def report_issue_endpoint(
    order_id: UUID,
    payload: ReportIssueRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SupportTicketResponse:
    """Report a missing/damaged item and trigger Blinkit-style 1-tap instant refund."""
    ticket = await report_order_issue(
        session,
        customer_id=user.id,
        order_id=order_id,
        order_line_id=payload.order_line_id,
        issue_type=payload.issue_type,
        description=payload.description,
        auto_refund=payload.auto_refund,
    )
    await session.commit()
    await session.refresh(ticket)
    return SupportTicketResponse.model_validate(ticket)


@router.get("/tickets", response_model=list[SupportTicketResponse])
async def list_tickets_endpoint(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[SupportTicketResponse]:
    """List support tickets for the authenticated customer."""
    tickets = await list_customer_tickets(session, user.id)
    return [SupportTicketResponse.model_validate(t) for t in tickets]


@router.post("/orders/{order_id}/rate", response_model=OrderRatingResponse)
async def rate_order_endpoint(
    order_id: UUID,
    payload: OrderRatingRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> OrderRatingResponse:
    """Submit order, packing, and rider ratings with optional rider tip."""
    rating = await submit_order_rating_and_tip(
        session,
        customer_id=user.id,
        order_id=order_id,
        order_score=payload.order_score,
        packing_score=payload.packing_score,
        rider_score=payload.rider_score,
        tip_minor=payload.tip_minor,
        comment=payload.comment,
    )
    await session.commit()
    await session.refresh(rating)
    return OrderRatingResponse.model_validate(rating)
