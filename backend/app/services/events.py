from __future__ import annotations
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Alert, AuditLog, Device, Incident, IncidentHistory
from app.services.serializers import alert_payload, incident_payload
from app.websocket.manager import manager


async def publish_device(device: Device) -> None:
    from app.services.serializers import device_payload
    await manager.broadcast("device.update", device_payload(device))


async def create_alert(
    db: Session, device: Device, category: str, priority: str, classification: str,
    scenario: str, readings: dict, create_incident: bool = False, actor_id: int | None = None,
) -> Alert:
    # Simulator ticks can repeat the same condition. Suppress a near-identical event
    # rather than creating an incident on every telemetry interval.
    duplicate = db.scalar(
        select(Alert).where(
            Alert.device_id == device.id,
            Alert.classification == classification,
            Alert.simulation_scenario == scenario,
            Alert.created_at >= datetime.now(timezone.utc) - timedelta(seconds=20),
        ).order_by(Alert.created_at.desc())
    )
    if duplicate:
        return duplicate
    alert = Alert(
        alert_code=f"ALT-{datetime.now(timezone.utc):%Y%m%d}-{uuid4().hex[:6].upper()}",
        device_id=device.id, category=category, priority=priority, classification=classification,
        station_id=device.station_id, reading_snapshot=readings, simulation_scenario=scenario,
    )
    db.add(alert)
    db.flush()
    incident = None
    if create_incident:
        incident = Incident(
            incident_code=f"INC-{datetime.now(timezone.utc):%Y%m%d}-{uuid4().hex[:6].upper()}",
            alert_id=alert.id,
        )
        db.add(incident)
        db.flush()
        db.add(IncidentHistory(incident_id=incident.id, changed_by_id=actor_id, previous_status=None,
                               new_status="PENDING_VERIFICATION", note="Created from simulated event."))
    db.add(AuditLog(actor_id=actor_id, action="ALERT_CREATED", entity_type="alert", entity_id=str(alert.id),
                    detail={"classification": classification, "simulated": True}))
    db.commit()
    db.refresh(alert)
    await manager.broadcast("alert.created", alert_payload(alert))
    if incident:
        db.refresh(incident)
        await manager.broadcast("incident.created", incident_payload(incident))
    return alert

