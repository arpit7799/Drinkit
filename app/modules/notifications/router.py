"""FastAPI routes for customer notification feed and outbox sync."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.modules.auth.dependencies import get_current_user
from app.modules.notifications.schemas import (
    NotificationLogResponse,
    NotificationSyncResponse,
)
from app.modules.notifications.service import (
    list_user_notifications,
    sync_outbox_to_notifications,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationLogResponse])
async def get_notifications(
    limit: int = Query(default=30, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[NotificationLogResponse]:
    """Return recent push/SMS notifications for the authenticated user."""
    items = await list_user_notifications(session, user.id, limit=limit)
    return [NotificationLogResponse.model_validate(i) for i in items]


@router.post("/sync-outbox", response_model=NotificationSyncResponse)
async def sync_notifications(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> NotificationSyncResponse:
    """Materialize notifications from domain outbox events for the authenticated user."""
    processed, created = await sync_outbox_to_notifications(session, user_id=user.id)
    await session.commit()
    return NotificationSyncResponse(
        processed_events=processed,
        notifications_created=created,
    )
