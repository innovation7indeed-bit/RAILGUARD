from __future__ import annotations
import csv
import io
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from app.api.deps import allow, current_user
from app.core.database import get_db
from app.models import Alert, AuditLog, Device, DeviceAssignment, Incident, IncidentHistory, InspectionSession, RailwayStation, RobotMission, SensorReading, SimulationScenario, User
from app.core.security import hash_password
from app.schemas import AlertOut, CommandRequest, DeviceCreate, DeviceOut, DeviceUpdate, IncidentOut, IncidentUpdate, MissionOut, ScenarioOut, StationOut, UserCreate, UserOut
from app.services.serializers import alert_payload, device_payload, incident_payload
from app.services.simulation import simulator
from app.websocket.manager import manager

router = APIRouter(tags=["operations"])


def alert_out(alert: Alert) -> dict:
    return alert_payload(alert)


@router.get("/stations", response_model=list[StationOut])
def stations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(RailwayStation).order_by(RailwayStation.name)).all()


@router.get("/devices", response_model=list[DeviceOut])
def devices(device_type: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    statement = select(Device).order_by(Device.device_code)
    if device_type: statement = statement.where(Device.device_type == device_type.upper())
    return db.scalars(statement).all()


@router.post("/devices", response_model=DeviceOut, status_code=201)
def create_device(payload: DeviceCreate, user: User = Depends(allow("ADMINISTRATOR")), db: Session = Depends(get_db)):
    if db.scalar(select(Device).where(Device.device_code == payload.device_code)):
        raise HTTPException(409, "A device with this ID already exists")
    if payload.station_id and not db.get(RailwayStation, payload.station_id): raise HTTPException(422, "Station does not exist")
    if payload.assigned_user_id and not db.get(User, payload.assigned_user_id): raise HTTPException(422, "Assigned user does not exist")
    device = Device(**payload.model_dump())
    db.add(device)
    db.flush()
    db.add(DeviceAssignment(device_id=device.id, user_id=device.assigned_user_id, station_id=device.station_id, assigned_by_id=user.id))
    db.add(AuditLog(actor_id=user.id, action="DEVICE_REGISTERED", entity_type="device", entity_id=str(device.id), detail={"code": device.device_code}))
    db.commit(); db.refresh(device)
    return device


@router.patch("/devices/{device_id}", response_model=DeviceOut)
async def update_device(device_id: int, payload: DeviceUpdate, user: User = Depends(allow("ADMINISTRATOR")), db: Session = Depends(get_db)):
    device = db.get(Device, device_id)
    if not device: raise HTTPException(404, "Device not found")
    changes = payload.model_dump(exclude_unset=True)
    if "station_id" in changes and changes["station_id"] and not db.get(RailwayStation, changes["station_id"]): raise HTTPException(422, "Station does not exist")
    for key, value in changes.items(): setattr(device, key, value)
    db.add(AuditLog(actor_id=user.id, action="DEVICE_UPDATED", entity_type="device", entity_id=str(device.id), detail=changes))
    db.commit(); db.refresh(device)
    await manager.broadcast("device.update", device_payload(device))
    return device


@router.post("/devices/{device_id}/commands")
async def device_command(device_id: int, payload: CommandRequest, user: User = Depends(allow("ADMINISTRATOR", "INSPECTION_OPERATOR")), db: Session = Depends(get_db)):
    device = db.get(Device, device_id)
    if not device: raise HTTPException(404, "Device not found")
    if user.role == "INSPECTION_OPERATOR" and device.assigned_user_id not in (None, user.id):
        raise HTTPException(403, "This device is assigned to another operator")
    result = await simulator.command(db, device, payload.action, user.id, payload.direction, payload.speed, payload.scenario)
    return {"message": result["message"], "device": device_payload(result.get("device", device))}


@router.get("/devices/{device_id}/readings")
def readings(device_id: int, limit: int = 40, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Device, device_id): raise HTTPException(404, "Device not found")
    data = db.scalars(select(SensorReading).where(SensorReading.device_id == device_id).order_by(SensorReading.captured_at.desc()).limit(min(limit, 200))).all()
    return [
        {"id": item.id, "captured_at": item.captured_at, "chemical_response": item.chemical_response, "temperature": item.temperature,
         "humidity": item.humidity, "sensitivity": item.sensitivity, "confidence": item.confidence, "health": item.health, "classification": item.classification}
        for item in reversed(data)
    ]


@router.get("/devices/{device_id}/missions", response_model=list[MissionOut])
def missions(device_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    missions = db.scalars(select(RobotMission).where(RobotMission.device_id == device_id).options(selectinload(RobotMission.waypoints))).all()
    return [{"id": m.id, "name": m.name, "status": m.status, "current_waypoint_index": m.current_waypoint_index, "waypoint_count": len(m.waypoints)} for m in missions]


@router.get("/scenarios", response_model=list[ScenarioOut])
def scenarios(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(SimulationScenario).where(SimulationScenario.is_active == True).order_by(SimulationScenario.id)).all()  # noqa: E712


@router.get("/alerts", response_model=list[AlertOut])
def alerts(limit: int = 40, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Alert).options(selectinload(Alert.device).selectinload(Device.station)).order_by(Alert.created_at.desc()).limit(min(limit, 200))).all()
    return [alert_out(row) for row in rows]


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: int, user: User = Depends(allow("ADMINISTRATOR", "RPF_OFFICER")), db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert: raise HTTPException(404, "Alert not found")
    if not alert.acknowledged_at:
        alert.acknowledged_at, alert.acknowledged_by_id = datetime.now(timezone.utc), user.id
        db.add(AuditLog(actor_id=user.id, action="ALERT_ACKNOWLEDGED", entity_type="alert", entity_id=str(alert.id), detail={}))
        db.commit(); db.refresh(alert)
        await manager.broadcast("alert.updated", alert_out(alert))
    return alert_out(alert)


@router.get("/incidents", response_model=list[IncidentOut])
def incidents(status_filter: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    statement = select(Incident).options(selectinload(Incident.alert).selectinload(Alert.device).selectinload(Device.station)).order_by(Incident.updated_at.desc())
    if status_filter: statement = statement.where(Incident.status == status_filter)
    return [incident_payload(item) for item in db.scalars(statement).all()]


@router.patch("/incidents/{incident_id}", response_model=IncidentOut)
async def update_incident(incident_id: int, payload: IncidentUpdate, user: User = Depends(allow("ADMINISTRATOR", "RPF_OFFICER")), db: Session = Depends(get_db)):
    incident = db.scalar(select(Incident).where(Incident.id == incident_id).options(selectinload(Incident.alert).selectinload(Alert.device).selectinload(Device.station)))
    if not incident: raise HTTPException(404, "Incident not found")
    old = incident.status
    incident.status, incident.remarks = payload.status, payload.remarks
    if payload.status in {"VERIFIED", "FALSE_ALARM", "RESOLVED", "CLOSED"}:
        incident.verified_by_id, incident.verified_at = user.id, datetime.now(timezone.utc)
    db.add(IncidentHistory(incident_id=incident.id, changed_by_id=user.id, previous_status=old, new_status=payload.status, note=payload.remarks))
    db.add(AuditLog(actor_id=user.id, action="INCIDENT_STATUS_CHANGED", entity_type="incident", entity_id=str(incident.id), detail={"from": old, "to": payload.status}))
    db.commit(); db.refresh(incident)
    event = incident_payload(incident)
    await manager.broadcast("incident.updated", event)
    return event


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Device.id))) or 0
    handheld = db.scalar(select(func.count(Device.id)).where(Device.device_type == "HANDHELD", Device.operational_status == "ONLINE")) or 0
    robots = db.scalar(select(func.count(Device.id)).where(Device.device_type == "QUADRUPED", Device.operational_status == "ONLINE")) or 0
    inspections = db.scalar(select(func.count(InspectionSession.id))) or 0
    pending = db.scalar(select(func.count(Incident.id)).where(Incident.status.in_(["PENDING_VERIFICATION", "UNDER_INVESTIGATION"]))) or 0
    resolved = db.scalar(select(func.count(Incident.id)).where(Incident.status.in_(["RESOLVED", "CLOSED"]))) or 0
    offline = db.scalar(select(func.count(Device.id)).where(Device.operational_status == "OFFLINE")) or 0
    suspicious = db.scalar(select(func.count(Alert.id)).where(Alert.category.in_(["SUSPICIOUS", "CRITICAL"]))) or 0
    alerts_data = alerts(8, user, db)
    device_rows = db.scalars(select(Device).options(selectinload(Device.station)).order_by(Device.device_code)).all()
    return {
        "metrics": {"total_devices": total, "active_handheld": handheld, "active_robots": robots, "total_inspections": inspections,
                    "suspicious_events": suspicious, "pending_verification": pending, "resolved_incidents": resolved, "offline_devices": offline},
        "alerts": alerts_data, "devices": [device_payload(d) for d in device_rows],
        "activity": [{"when": a.occurred_at, "action": a.action.replace("_", " "), "detail": a.detail} for a in db.scalars(select(AuditLog).order_by(AuditLog.occurred_at.desc()).limit(12)).all()],
    }


@router.get("/analytics/overview")
def analytics(user: User = Depends(current_user), db: Session = Depends(get_db)):
    station_rows = db.execute(select(RailwayStation.name, func.count(InspectionSession.id)).outerjoin(InspectionSession, InspectionSession.station_id == RailwayStation.id).group_by(RailwayStation.id).order_by(RailwayStation.name)).all()
    alert_rows = db.execute(select(Alert.category, func.count(Alert.id)).group_by(Alert.category)).all()
    device_rows = db.execute(select(Device.device_type, Device.operational_status, func.count(Device.id)).group_by(Device.device_type, Device.operational_status)).all()
    return {"station_inspections": [{"station": name, "inspections": count} for name, count in station_rows],
            "alert_distribution": [{"category": category, "count": count} for category, count in alert_rows],
            "device_status": [{"type": type_, "status": status, "count": count} for type_, status, count in device_rows]}


@router.get("/users", response_model=list[UserOut])
def users(user: User = Depends(allow("ADMINISTRATOR")), db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.full_name)).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(payload: UserCreate, user: User = Depends(allow("ADMINISTRATOR")), db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == str(payload.email).lower())):
        raise HTTPException(409, "An account with this email already exists")
    account = User(email=str(payload.email).lower(), full_name=payload.full_name, password_hash=hash_password(payload.password), role=payload.role)
    db.add(account); db.flush()
    db.add(AuditLog(actor_id=user.id, action="USER_CREATED", entity_type="user", entity_id=str(account.id), detail={"role": account.role}))
    db.commit(); db.refresh(account)
    return account


@router.get("/reports/inspections")
def inspection_report(format: str = "csv", user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(InspectionSession, Device).join(Device, InspectionSession.device_id == Device.id).order_by(InspectionSession.started_at.desc())).all()
    fields = ["session_id", "device", "started_at_utc", "ended_at_utc", "status", "scenario", "simulated"]
    data = [[session.id, device.device_code, session.started_at.isoformat(), session.ended_at.isoformat() if session.ended_at else "", session.status, session.scenario, "yes"] for session, device in rows]
    if format == "csv":
        stream = io.StringIO(); writer = csv.writer(stream); writer.writerow(fields); writer.writerows(data)
        return Response(stream.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=railguard-inspections.csv"})
    if format == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Inspections"; ws.append(fields)
        for row in data: ws.append(row)
        binary = io.BytesIO(); wb.save(binary); binary.seek(0)
        return StreamingResponse(binary, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=railguard-inspections.xlsx"})
    if format == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        binary = io.BytesIO(); page = canvas.Canvas(binary, pagesize=A4); page.setTitle("RAILGUARD simulated inspection report")
        page.drawString(40, 800, "RAILGUARD — Simulated Inspection Report")
        page.drawString(40, 782, "All classifications and readings in this report are software simulations.")
        y = 752
        for row in data[:35]:
            page.drawString(40, y, f"#{row[0]}  {row[1]}  {row[4]}  {row[5]}")
            y -= 18
            if y < 50: page.showPage(); y = 800
        page.save(); binary.seek(0)
        return StreamingResponse(binary, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=railguard-inspections.pdf"})
    raise HTTPException(422, "Supported formats are csv, xlsx, and pdf")
