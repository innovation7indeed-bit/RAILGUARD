# RAILGUARD database schema

All timestamps are stored in UTC. The client renders operational times in India Standard Time.

| Area | Tables |
|---|---|
| Identity and deployment | `users`, `railway_stations`, `devices`, `device_assignments` |
| Simulation observations | `device_telemetry`, `sensor_readings`, `inspection_sessions`, `inspection_results` |
| Security workflow | `alerts`, `incidents`, `incident_history`, `audit_logs` |
| Simulation configuration | `simulation_scenarios`, `robot_missions`, `robot_waypoints` |

Key relationships are `device → telemetry/inspections/alerts`, `inspection_session → inspection_results`, `alert → incident`, and `incident → incident_history`. Device code, station code, user email, alert code, and incident code are unique. Operational status, device type, incident status, event time, and device foreign keys are indexed where they are queried frequently.

Use Alembic for schema changes after the initial baseline. Generate a candidate revision with:

```powershell
Set-Location backend
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

