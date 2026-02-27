from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TelemetryPayload(BaseModel):
    timestamp: datetime
    device_id: str
    pest_counts: dict[str, int] = Field(default_factory=dict)
    location: str | None = None
    source: str = "realtime"


class HeartbeatPayload(BaseModel):
    timestamp: datetime
    device_id: str
    location: str | None = None
