"""Pydantic schemas for customer notifications."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    order_id: UUID | None
    channel: str
    event_type: str
    title: str
    body: str
    status: str
    metadata_json: dict | None = None
    created_at: datetime


class NotificationSyncResponse(BaseModel):
    processed_events: int
    notifications_created: int
