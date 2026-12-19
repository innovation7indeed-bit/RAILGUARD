from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)


class User(Timestamped, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(40), default="RPF_OFFICER", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RailwayStation(Timestamped, Base):
    __tablename__ = "railway_stations"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180))
    city: Mapped[str] = mapped_column(String(120))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    is_demo_location: Mapped[bool] = mapped_column(Boolean, default=True)
    devices: Mapped[list[Device]] = relationship(back_populates="station")


class Device(Timestamped, Base):
    __tablename__ = "devices"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180))
    device_type: Mapped[str] = mapped_column(String(32), index=True)  # HANDHELD | QUADRUPED
    station_id: Mapped[int | None] = mapped_column(ForeignKey("railway_stations.id"))
    assigned_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    operational_status: Mapped[str] = mapped_column(String(32), default="OFFLINE", index=True)
    communication_status: Mapped[str] = mapped_column(String(32), default="OFFLINE")
    battery_percent: Mapped[float] = mapped_column(Float, default=100.0)
    sensor_health: Mapped[float] = mapped_column(Float, default=100.0)
    position_x: Mapped[float] = mapped_column(Float, default=0.0)
    position_y: Mapped[float] = mapped_column(Float, default=0.0)
    heading: Mapped[float] = mapped_column(Float, default=0.0)
    current_scenario: Mapped[str] = mapped_column(String(60), default="NORMAL_OPERATION")
    mission_status: Mapped[str] = mapped_column(String(32), default="IDLE")
    mission_progress: Mapped[float] = mapped_column(Float, default=0.0)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    station: Mapped[RailwayStation | None] = relationship(back_populates="devices")
    assigned_user: Mapped[User | None] = relationship()
    telemetry: Mapped[list[DeviceTelemetry]] = relationship(back_populates="device", cascade="all, delete-orphan")
    inspections: Mapped[list[InspectionSession]] = relationship(back_populates="device")
    alerts: Mapped[list[Alert]] = relationship(back_populates="device")


class DeviceAssignment(Timestamped, Base):
    __tablename__ = "device_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    station_id: Mapped[int | None] = mapped_column(ForeignKey("railway_stations.id"))
    assigned_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DeviceTelemetry(Base):
    __tablename__ = "device_telemetry"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
    battery_percent: Mapped[float] = mapped_column(Float)
    temperature: Mapped[float] = mapped_column(Float)
    humidity: Mapped[float] = mapped_column(Float)
    sensor_health: Mapped[float] = mapped_column(Float)
    position_x: Mapped[float] = mapped_column(Float, default=0.0)
    position_y: Mapped[float] = mapped_column(Float, default=0.0)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    device: Mapped[Device] = relationship(back_populates="telemetry")


class InspectionSession(Timestamped, Base):
    __tablename__ = "inspection_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    operator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    station_id: Mapped[int | None] = mapped_column(ForeignKey("railway_stations.id"))
    scenario: Mapped[str] = mapped_column(String(60), default="NORMAL_OPERATION")
    device: Mapped[Device] = relationship(back_populates="inspections")
    results: Mapped[list[InspectionResult]] = relationship(back_populates="session", cascade="all, delete-orphan")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("inspection_sessions.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
    chemical_response: Mapped[float] = mapped_column(Float)
    temperature: Mapped[float] = mapped_column(Float)
    humidity: Mapped[float] = mapped_column(Float)
    sensitivity: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    health: Mapped[float] = mapped_column(Float)
    classification: Mapped[str] = mapped_column(String(64), default="NORMAL")


class InspectionResult(Timestamped, Base):
    __tablename__ = "inspection_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("inspection_sessions.id"), index=True)
    classification: Mapped[str] = mapped_column(String(64))
    confidence: Mapped[float] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)
    simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    session: Mapped[InspectionSession] = relationship(back_populates="results")


class Alert(Timestamped, Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(primary_key=True)
    alert_code: Mapped[str] = mapped_column(String(48), unique=True, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    priority: Mapped[str] = mapped_column(String(20), index=True)
    classification: Mapped[str] = mapped_column(String(80))
    station_id: Mapped[int | None] = mapped_column(ForeignKey("railway_stations.id"))
    reading_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    simulation_scenario: Mapped[str] = mapped_column(String(64))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    device: Mapped[Device] = relationship(back_populates="alerts")
    incident: Mapped[Incident | None] = relationship(back_populates="alert", uselist=False)


class Incident(Timestamped, Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    incident_code: Mapped[str] = mapped_column(String(48), unique=True, index=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), unique=True)
    status: Mapped[str] = mapped_column(String(40), default="PENDING_VERIFICATION", index=True)
    remarks: Mapped[str | None] = mapped_column(Text)
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    alert: Mapped[Alert] = relationship(back_populates="incident")
    history: Mapped[list[IncidentHistory]] = relationship(back_populates="incident", cascade="all, delete-orphan")


class IncidentHistory(Base):
    __tablename__ = "incident_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    previous_status: Mapped[str | None] = mapped_column(String(40))
    new_status: Mapped[str] = mapped_column(String(40))
    note: Mapped[str | None] = mapped_column(Text)
    incident: Mapped[Incident] = relationship(back_populates="history")


class SimulationScenario(Timestamped, Base):
    __tablename__ = "simulation_scenarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RobotMission(Timestamped, Base):
    __tablename__ = "robot_missions"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    name: Mapped[str] = mapped_column(String(180))
    status: Mapped[str] = mapped_column(String(32), default="DRAFT")
    current_waypoint_index: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    waypoints: Mapped[list[RobotWaypoint]] = relationship(back_populates="mission", cascade="all, delete-orphan", order_by="RobotWaypoint.sequence")


class RobotWaypoint(Base):
    __tablename__ = "robot_waypoints"
    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("robot_missions.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(120))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    dwell_seconds: Mapped[int] = mapped_column(Integer, default=3)
    mission: Mapped[RobotMission] = relationship(back_populates="waypoints")
    __table_args__ = (UniqueConstraint("mission_id", "sequence"),)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(120), index=True)
    entity_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[str] = mapped_column(String(80))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
