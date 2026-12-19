from app.models import Alert, Device, Incident, RailwayStation


def device_payload(device: Device) -> dict:
    return {
        "id": device.id, "device_code": device.device_code, "name": device.name,
        "device_type": device.device_type, "station_id": device.station_id,
        "station_name": device.station.name if device.station else None,
        "operational_status": device.operational_status, "communication_status": device.communication_status,
        "battery_percent": round(device.battery_percent, 1), "sensor_health": round(device.sensor_health, 1),
        "position_x": round(device.position_x, 2), "position_y": round(device.position_y, 2),
        "heading": round(device.heading, 1), "current_scenario": device.current_scenario,
        "mission_status": device.mission_status, "mission_progress": round(device.mission_progress, 1),
        "last_seen_at": device.last_seen_at.isoformat() if device.last_seen_at else None,
    }


def alert_payload(alert: Alert) -> dict:
    device = alert.device
    station: RailwayStation | None = device.station if device else None
    return {
        "id": alert.id, "alert_code": alert.alert_code, "device_id": alert.device_id,
        "device_code": device.device_code, "device_type": device.device_type,
        "category": alert.category, "priority": alert.priority, "classification": alert.classification,
        "station_name": station.name if station else None, "created_at": alert.created_at.isoformat(),
        "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
        "simulation_scenario": alert.simulation_scenario, "reading_snapshot": alert.reading_snapshot,
    }


def incident_payload(incident: Incident) -> dict:
    return {
        "id": incident.id, "incident_code": incident.incident_code, "status": incident.status,
        "remarks": incident.remarks, "created_at": incident.created_at.isoformat(),
        "updated_at": incident.updated_at.isoformat(), "alert": alert_payload(incident.alert),
    }

