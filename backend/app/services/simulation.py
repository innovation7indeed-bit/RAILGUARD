from __future__ import annotations
import asyncio
import math
import random
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.core.database import SessionLocal
from app.models import Device, DeviceTelemetry, InspectionResult, InspectionSession, RobotMission, SensorReading, SimulationScenario
from app.services.events import create_alert, publish_device


SUSPICIOUS_SCENARIOS = {"SUSPICIOUS_DETECTION", "SIMULATED_NARCOTICS", "SIMULATED_EXPLOSIVES", "EMERGENCY_EVENT"}


class SimulationService:
    """Authoritative state machine for software-only device simulators."""

    def _reading(self, device: Device) -> dict:
        wave = math.sin(datetime.now(timezone.utc).timestamp() / 5 + device.id)
        scenario = device.current_scenario
        abnormal = scenario in SUSPICIOUS_SCENARIOS
        malfunction = scenario == "DEVICE_MALFUNCTION"
        response = 22 + wave * 5 + random.uniform(-2, 2) + (58 if abnormal else 0)
        health = max(5, device.sensor_health - (45 if malfunction else 0))
        classification = "NORMAL"
        if scenario == "SIMULATED_NARCOTICS": classification = "SUSPECTED NARCOTICS"
        elif scenario == "SIMULATED_EXPLOSIVES": classification = "SUSPECTED EXPLOSIVES"
        elif scenario == "SUSPICIOUS_DETECTION": classification = "ABNORMAL"
        elif scenario == "DEVICE_MALFUNCTION": classification = "SENSOR FAILURE"
        elif scenario == "NETWORK_FAILURE": classification = "COMMUNICATION FAILURE"
        return {
            "chemical_response": round(max(0, response), 1), "temperature": round(27 + wave * 2 + random.uniform(-.5, .5), 1),
            "humidity": round(58 + wave * 8 + random.uniform(-2, 2), 1), "sensitivity": round(max(0, health - 3), 1),
            "confidence": round(91 if abnormal else max(50, health - 5), 1), "health": round(health, 1),
            "classification": classification,
        }

    def _active_session(self, db: Session, device_id: int) -> InspectionSession | None:
        return db.scalar(select(InspectionSession).where(InspectionSession.device_id == device_id,
                         InspectionSession.status == "ACTIVE").order_by(InspectionSession.id.desc()))

    async def command(self, db: Session, device: Device, action: str, actor_id: int, direction: str | None = None,
                      speed: float = 1, scenario: str | None = None) -> dict:
        if action == "POWER_ON":
            if device.battery_percent <= 0: raise HTTPException(409, "Recharge or reset the simulator before powering on")
            device.operational_status, device.communication_status, device.last_seen_at = "ONLINE", "CONNECTED", datetime.now(timezone.utc)
        elif action == "POWER_OFF":
            device.operational_status, device.communication_status, device.mission_status = "OFFLINE", "OFFLINE", "IDLE"
        elif action == "SET_SCENARIO":
            if not scenario: raise HTTPException(422, "A scenario code is required")
            if not db.scalar(select(SimulationScenario).where(SimulationScenario.code == scenario, SimulationScenario.is_active == True)):  # noqa: E712
                raise HTTPException(422, "Unknown or inactive simulation scenario")
            device.current_scenario = scenario
            if scenario == "NETWORK_FAILURE":
                device.communication_status, device.operational_status = "OFFLINE", "OFFLINE"
                await create_alert(db, device, "DEVICE_FAILURE", "WARNING", "COMMUNICATION FAILURE", scenario, self._reading(device), False, actor_id)
            elif scenario == "LOW_BATTERY":
                device.battery_percent = min(device.battery_percent, 19)
                await create_alert(db, device, "WARNING", "WARNING", "LOW BATTERY", scenario, self._reading(device), False, actor_id)
            elif scenario == "DEVICE_MALFUNCTION":
                await create_alert(db, device, "DEVICE_FAILURE", "WARNING", "SENSOR MALFUNCTION", scenario, self._reading(device), False, actor_id)
        elif action == "RESTORE_NETWORK":
            device.communication_status = "CONNECTED"
            if device.battery_percent > 0: device.operational_status = "ONLINE"
            device.current_scenario = "NORMAL_OPERATION"
        elif action == "RESET":
            device.operational_status, device.communication_status = "OFFLINE", "OFFLINE"
            device.battery_percent, device.sensor_health, device.current_scenario = 100, 100, "NORMAL_OPERATION"
            device.mission_status, device.mission_progress, device.position_x, device.position_y, device.heading = "IDLE", 0, -7 if device.device_type == "QUADRUPED" else 0, -3.5 if device.device_type == "QUADRUPED" else 0, 0
        elif action == "START_INSPECTION":
            if device.operational_status != "ONLINE" or device.communication_status != "CONNECTED": raise HTTPException(409, "Device must be online and connected")
            if not self._active_session(db, device.id):
                db.add(InspectionSession(device_id=device.id, operator_id=actor_id, station_id=device.station_id, scenario=device.current_scenario))
        elif action == "STOP_INSPECTION":
            session = self._active_session(db, device.id)
            if session:
                session.status, session.ended_at = "COMPLETED", datetime.now(timezone.utc)
        elif action == "SCAN":
            if not self._active_session(db, device.id): raise HTTPException(409, "Start an inspection before scanning")
            await self.scan(db, device, actor_id)
        elif action == "EMERGENCY":
            reading = self._reading(device)
            await create_alert(db, device, "CRITICAL", "CRITICAL", "SIMULATED EMERGENCY EVENT", "EMERGENCY_EVENT", reading, True, actor_id)
            return {"message": "Simulated emergency alert dispatched"}
        elif action in {"MOVE", "STOP", "RETURN_BASE", "START_MISSION", "PAUSE_MISSION", "RESUME_MISSION", "ABORT_MISSION"}:
            if device.device_type != "QUADRUPED": raise HTTPException(422, "Robot commands require a quadruped device")
            await self.robot_command(db, device, action, direction, speed, actor_id)
        db.commit()
        db.refresh(device)
        await publish_device(device)
        return {"message": f"{action.replace('_', ' ').title()} accepted", "device": device}

    async def robot_command(self, db: Session, device: Device, action: str, direction: str | None, speed: float, actor_id: int) -> None:
        if device.operational_status != "ONLINE" and action not in {"ABORT_MISSION"}: raise HTTPException(409, "Robot must be powered on")
        mission = db.scalar(select(RobotMission).where(RobotMission.device_id == device.id).order_by(RobotMission.id.desc()))
        if action == "MOVE":
            delta = 0.75 * speed
            if direction == "FORWARD": device.position_y = min(5.5, device.position_y + delta)
            elif direction == "BACKWARD": device.position_y = max(-5.5, device.position_y - delta)
            elif direction == "LEFT": device.position_x = max(-9.0, device.position_x - delta)
            elif direction == "RIGHT": device.position_x = min(9.0, device.position_x + delta)
            elif direction == "ROTATE_CW": device.heading = (device.heading + 20) % 360
            elif direction == "ROTATE_CCW": device.heading = (device.heading - 20) % 360
            device.battery_percent = max(0, device.battery_percent - .4 * speed)
            device.mission_status = "MANUAL"
        elif action == "STOP": device.mission_status = "IDLE"
        elif action == "RETURN_BASE":
            device.position_x, device.position_y, device.mission_status, device.mission_progress = -7, -3.5, "RETURNED", 100
        elif action == "START_MISSION":
            if not mission: raise HTTPException(409, "No inspection route configured")
            mission.status, mission.current_waypoint_index, mission.started_at = "RUNNING", 0, datetime.now(timezone.utc)
            device.mission_status, device.mission_progress = "RUNNING", 0
            if not self._active_session(db, device.id): db.add(InspectionSession(device_id=device.id, operator_id=actor_id, station_id=device.station_id, scenario=device.current_scenario))
        elif action == "PAUSE_MISSION" and mission:
            mission.status, device.mission_status = "PAUSED", "PAUSED"
        elif action == "RESUME_MISSION" and mission:
            mission.status, device.mission_status = "RUNNING", "RUNNING"
        elif action == "ABORT_MISSION" and mission:
            mission.status, device.mission_status = "ABORTED", "IDLE"

    async def scan(self, db: Session, device: Device, actor_id: int | None) -> None:
        session = self._active_session(db, device.id)
        reading = self._reading(device)
        db.add(SensorReading(device_id=device.id, session_id=session.id if session else None, **reading))
        db.add(InspectionResult(session_id=session.id, classification=reading["classification"], confidence=reading["confidence"], simulated=True))
        db.commit()
        if reading["classification"] in {"SUSPECTED NARCOTICS", "SUSPECTED EXPLOSIVES", "ABNORMAL"}:
            await create_alert(db, device, "SUSPICIOUS", "HIGH", reading["classification"], device.current_scenario, reading, True, actor_id)
        elif reading["classification"] in {"SENSOR FAILURE", "COMMUNICATION FAILURE"}:
            await create_alert(db, device, "DEVICE_FAILURE", "WARNING", reading["classification"], device.current_scenario, reading, False, actor_id)

    async def tick(self) -> None:
        db = SessionLocal()
        try:
            devices = db.scalars(select(Device).where(Device.operational_status == "ONLINE", Device.communication_status == "CONNECTED")).all()
            for device in devices:
                device.last_seen_at = datetime.now(timezone.utc)
                if device.current_scenario == "LOW_BATTERY": device.battery_percent = max(0, device.battery_percent - 2.5)
                elif device.device_type == "QUADRUPED" and device.mission_status == "RUNNING": device.battery_percent = max(0, device.battery_percent - .6)
                else: device.battery_percent = max(0, device.battery_percent - .05)
                if device.battery_percent <= 0:
                    device.operational_status, device.mission_status = "OFFLINE", "BATTERY_DEPLETED"
                session = self._active_session(db, device.id)
                if session:
                    await self.scan(db, device, None)
                if device.device_type == "QUADRUPED" and device.mission_status == "RUNNING":
                    await self.advance_mission(db, device)
                reading = self._reading(device)
                db.add(DeviceTelemetry(device_id=device.id, battery_percent=device.battery_percent, temperature=reading["temperature"], humidity=reading["humidity"], sensor_health=reading["health"], position_x=device.position_x, position_y=device.position_y, payload={"simulated": True, "mission_status": device.mission_status}))
            db.commit()
            for device in devices:
                db.refresh(device)
                await publish_device(device)
        finally:
            db.close()

    async def advance_mission(self, db: Session, device: Device) -> None:
        mission = db.scalar(select(RobotMission).where(RobotMission.device_id == device.id, RobotMission.status == "RUNNING").order_by(RobotMission.id.desc()))
        if not mission or not mission.waypoints: return
        target = mission.waypoints[min(mission.current_waypoint_index, len(mission.waypoints) - 1)]
        dx, dy = target.x - device.position_x, target.y - device.position_y
        distance = math.hypot(dx, dy)
        if distance < 1.0:
            mission.current_waypoint_index += 1
            if mission.current_waypoint_index >= len(mission.waypoints):
                mission.status, mission.completed_at, device.mission_status, device.mission_progress = "COMPLETED", datetime.now(timezone.utc), "COMPLETED", 100
                session = self._active_session(db, device.id)
                if session: session.status, session.ended_at = "COMPLETED", datetime.now(timezone.utc)
                return
        else:
            step = min(.8, distance)
            device.position_x += step * dx / distance
            device.position_y += step * dy / distance
            device.heading = math.degrees(math.atan2(dy, dx))
        device.mission_progress = min(99, mission.current_waypoint_index / len(mission.waypoints) * 100)


simulator = SimulationService()


async def simulator_loop(interval: int) -> None:
    while True:
        try:
            await simulator.tick()
        except Exception as error:
            # The API stays alive if a simulator event fails; the next tick can retry.
            print(f"Simulator tick failed: {error}")
        await asyncio.sleep(interval)
