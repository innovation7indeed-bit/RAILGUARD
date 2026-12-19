from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Device, RailwayStation, RobotMission, RobotWaypoint, SimulationScenario

STATIONS = [
    ("MAS", "Chennai Central", "Chennai", 13.0827, 80.2707),
    ("MS", "Chennai Egmore", "Chennai", 13.0732, 80.2609),
    ("CBE", "Coimbatore Junction", "Coimbatore", 11.0168, 76.9558),
    ("MDU", "Madurai Junction", "Madurai", 9.9190, 78.1190),
    ("TPJ", "Tiruchirappalli Junction", "Tiruchirappalli", 10.7905, 78.7047),
    ("TEN", "Tirunelveli Junction", "Tirunelveli", 8.7139, 77.7567),
]
SCENARIOS = [
    ("NORMAL_OPERATION", "Normal operation", "Normal synthetic readings; no suspicious event."),
    ("SUSPICIOUS_DETECTION", "Suspicious detection", "An anomalous synthetic response requiring verification."),
    ("SIMULATED_NARCOTICS", "Simulated narcotics alert", "A simulated suspicious narcotics classification requiring human verification."),
    ("SIMULATED_EXPLOSIVES", "Simulated explosives alert", "A simulated suspicious explosives classification requiring human verification."),
    ("DEVICE_MALFUNCTION", "Device malfunction", "Sensor health declines and a device warning is generated."),
    ("LOW_BATTERY", "Low battery", "Battery is gradually drained and a warning is raised."),
    ("NETWORK_FAILURE", "Network failure", "Communication is suspended until explicitly restored."),
    ("EMERGENCY_EVENT", "Emergency event", "A high-priority simulated notification."),
]


def seed_reference_data(db: Session) -> None:
    if not db.scalar(select(RailwayStation.id).limit(1)):
        db.add_all([RailwayStation(code=code, name=name, city=city, latitude=lat, longitude=lon)
                    for code, name, city, lat, lon in STATIONS])
        db.commit()
    if not db.scalar(select(SimulationScenario.id).limit(1)):
        db.add_all([SimulationScenario(code=code, name=name, description=description, config={})
                    for code, name, description in SCENARIOS])
        db.commit()
    chennai = db.scalar(select(RailwayStation).where(RailwayStation.code == "MAS"))
    if not db.scalar(select(Device.id).limit(1)):
        handheld = Device(device_code="HD-001", name="Handheld Demonstrator 01", device_type="HANDHELD", station_id=chennai.id)
        robot = Device(device_code="QR-001", name="Quadruped Demonstrator 01", device_type="QUADRUPED", station_id=chennai.id,
                       position_x=-7.0, position_y=-3.5)
        db.add_all([handheld, robot])
        db.commit()
        db.refresh(robot)
        mission = RobotMission(device_id=robot.id, name="Platform A standard inspection")
        db.add(mission)
        db.flush()
        db.add_all([
            RobotWaypoint(mission_id=mission.id, sequence=0, label="Base", x=-7, y=-3.5),
            RobotWaypoint(mission_id=mission.id, sequence=1, label="Waiting area", x=-2, y=-1.5),
            RobotWaypoint(mission_id=mission.id, sequence=2, label="Luggage zone", x=3, y=1.5),
            RobotWaypoint(mission_id=mission.id, sequence=3, label="Platform end", x=7, y=-2.0),
            RobotWaypoint(mission_id=mission.id, sequence=4, label="Base return", x=-7, y=-3.5),
        ])
        db.commit()

