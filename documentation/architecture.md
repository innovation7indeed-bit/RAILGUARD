# RAILGUARD architecture

RAILGUARD separates presentation, API, persistence, and simulation responsibilities.

```text
React / Vite client
  ├─ REST: authentication, registry, incidents, reports
  └─ WebSocket: device, alert and incident updates
FastAPI service
  ├─ JWT + role policy checks
  ├─ centralized alert / incident workflow
  ├─ simulator state machine and telemetry scheduler
  └─ report generator
SQLAlchemy persistence
  └─ SQLite locally, PostgreSQL when DATABASE_URL is configured
```

The browser never determines the authoritative device state. It sends an operator command to the API; the server validates permissions and device state, persists the transition, and broadcasts the resulting update. Both simulators use the same `Device`, `Alert`, `InspectionSession`, and `Incident` data model.

## Simulator safety boundary

The shipped application exposes software simulation commands only. It clearly labels readings as simulated and creates `PENDING_VERIFICATION` incidents for suspicious classifications. A future physical-device adapter must use a distinct authenticated endpoint and may not reuse the simulator command handler.

## Runtime tasks

At the configured telemetry interval, the server updates online simulated devices, stores telemetry, advances active robot waypoints, samples active inspections, and publishes WebSocket messages. Animation frames are intentionally not written to the database.

