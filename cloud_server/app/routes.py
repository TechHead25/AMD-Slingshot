from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from cloud_server.app.alerts import evaluate_thresholds
from cloud_server.app.database import get_db
from cloud_server.app.models import AlertEvent, DeviceStatus, TelemetryRecord

router = APIRouter()


class TelemetryIn(BaseModel):
    device_id: str
    timestamp: datetime
    pest_counts: dict[str, int] = Field(default_factory=dict)
    location: str | None = None
    source: str = "realtime"


class HeartbeatIn(BaseModel):
    device_id: str
    location: str | None = None
    timestamp: datetime


@router.post("/telemetry")
def post_telemetry(payload: TelemetryIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    telemetry = TelemetryRecord(
        device_id=payload.device_id,
        timestamp=payload.timestamp,
        pest_counts=payload.pest_counts,
        location=payload.location,
        source=payload.source,
    )
    db.add(telemetry)

    existing_device = db.execute(
        select(DeviceStatus).where(DeviceStatus.device_id == payload.device_id)
    ).scalar_one_or_none()
    if existing_device is None:
        existing_device = DeviceStatus(
            device_id=payload.device_id,
            location=payload.location,
            last_seen=datetime.now(timezone.utc),
        )
        db.add(existing_device)
    else:
        existing_device.last_seen = datetime.now(timezone.utc)
        if payload.location:
            existing_device.location = payload.location

    new_alerts = list(evaluate_thresholds(payload.device_id, payload.pest_counts))
    for alert in new_alerts:
        db.add(
            AlertEvent(
                device_id=alert["device_id"],
                pest_type=alert["pest_type"],
                count=alert["count"],
                threshold=alert["threshold"],
                message=alert["message"],
            )
        )

    db.commit()
    return {"ok": True, "alerts_triggered": len(new_alerts)}


@router.post("/heartbeat")
def post_heartbeat(payload: HeartbeatIn, db: Session = Depends(get_db)) -> dict[str, bool]:
    existing_device = db.execute(
        select(DeviceStatus).where(DeviceStatus.device_id == payload.device_id)
    ).scalar_one_or_none()
    if existing_device is None:
        existing_device = DeviceStatus(
            device_id=payload.device_id,
            location=payload.location,
            last_seen=payload.timestamp,
        )
        db.add(existing_device)
    else:
        existing_device.last_seen = payload.timestamp
        if payload.location:
            existing_device.location = payload.location
    db.commit()
    return {"ok": True}


@router.get("/devices")
def get_devices(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.execute(select(DeviceStatus).order_by(DeviceStatus.device_id.asc())).scalars().all()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=30)
    response: list[dict[str, Any]] = []
    for row in rows:
        last_seen = row.last_seen
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
        status = "ONLINE" if last_seen >= cutoff else "OFFLINE"
        response.append(
            {
                "device_id": row.device_id,
                "location": row.location,
                "status": status,
                "last_seen": last_seen,
            }
        )
    return response


@router.get("/pest-stats")
def get_pest_stats(db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = (
        db.execute(
            select(TelemetryRecord).order_by(desc(TelemetryRecord.timestamp)).limit(500)
        )
        .scalars()
        .all()
    )
    totals: dict[str, int] = {}
    realtime_points = 0
    synced_points = 0
    for row in rows:
        if row.source == "synced":
            synced_points += 1
        else:
            realtime_points += 1
        for pest, count in row.pest_counts.items():
            totals[pest] = totals.get(pest, 0) + int(count)
    return {
        "totals": totals,
        "records_considered": len(rows),
        "realtime_points": realtime_points,
        "synced_points": synced_points,
    }


@router.get("/alerts")
def get_alerts(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = (
        db.execute(select(AlertEvent).order_by(desc(AlertEvent.timestamp)).limit(100))
        .scalars()
        .all()
    )
    return [
        {
            "id": row.id,
            "device_id": row.device_id,
            "timestamp": row.timestamp,
            "pest_type": row.pest_type,
            "count": row.count,
            "threshold": row.threshold,
            "message": row.message,
            "resolved": row.resolved,
        }
        for row in rows
    ]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
