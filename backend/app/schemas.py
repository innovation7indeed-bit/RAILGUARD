from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

Role = Literal["ADMINISTRATOR", "RPF_OFFICER", "INSPECTION_OPERATOR"]


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BootstrapRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(APIModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    role: Role


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class StationOut(APIModel):
    id: int
    code: str
    name: str
    city: str
    latitude: float
    longitude: float
    is_demo_location: bool


class DeviceBase(BaseModel):
    device_code: str = Field(pattern=r"^[A-Z]{2,6}-[A-Z0-9]{2,20}$")
    name: str = Field(min_length=2, max_length=180)
    device_type: Literal["HANDHELD", "QUADRUPED"]
    station_id: int | None = None
    assigned_user_id: int | None = None


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    station_id: int | None = None
    assigned_user_id: int | None = None
    operational_status: str | None = None


class DeviceOut(APIModel):
    id: int
    device_code: str
    name: str
    device_type: str
    station_id: int | None
    operational_status: str
    communication_status: str
    battery_percent: float
    sensor_health: float
    position_x: float
    position_y: float
    heading: float
    current_scenario: str
    mission_status: str
    mission_progress: float
    last_seen_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CommandRequest(BaseModel):
    action: Literal[
        "POWER_ON", "POWER_OFF", "START_INSPECTION", "STOP_INSPECTION", "SCAN", "EMERGENCY",
        "RESET", "MOVE", "STOP", "RETURN_BASE", "START_MISSION", "PAUSE_MISSION", "RESUME_MISSION",
        "ABORT_MISSION", "SET_SCENARIO", "RESTORE_NETWORK"
    ]
    direction: Literal["FORWARD", "BACKWARD", "LEFT", "RIGHT", "ROTATE_CW", "ROTATE_CCW"] | None = None
    speed: float = Field(default=1.0, ge=0.1, le=3.0)
    scenario: str | None = None


class ReadingOut(APIModel):
    id: int
    captured_at: datetime
    chemical_response: float
    temperature: float
    humidity: float
    sensitivity: float
    confidence: float
    health: float
    classification: str


class AlertOut(BaseModel):
    id: int
    alert_code: str
    device_id: int
    device_code: str
    device_type: str
    category: str
    priority: str
    classification: str
    station_name: str | None
    created_at: datetime
    acknowledged_at: datetime | None
    simulation_scenario: str
    reading_snapshot: dict


class IncidentUpdate(BaseModel):
    status: Literal["PENDING_VERIFICATION", "UNDER_INVESTIGATION", "VERIFIED", "FALSE_ALARM", "RESOLVED", "CLOSED"]
    remarks: str | None = Field(default=None, max_length=2000)


class IncidentOut(BaseModel):
    id: int
    incident_code: str
    status: str
    remarks: str | None
    created_at: datetime
    updated_at: datetime
    alert: AlertOut


class ScenarioOut(APIModel):
    id: int
    code: str
    name: str
    description: str
    config: dict
    is_active: bool


class MissionOut(BaseModel):
    id: int
    name: str
    status: str
    current_waypoint_index: int
    waypoint_count: int

