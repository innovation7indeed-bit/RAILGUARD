# RAILGUARD API

Interactive OpenAPI documentation is available at `http://localhost:8010/docs` after starting the backend.

All routes below except bootstrap/login require `Authorization: Bearer <JWT>`.

| Route | Purpose | Access |
|---|---|---|
| `POST /api/auth/bootstrap` | One-time initial administrator creation | Only while user table is empty |
| `POST /api/auth/login` | Obtain a JWT session | Public |
| `POST /api/auth/demo` | Local password-free demonstration session | Only with `DEMO_MODE=true` |
| `GET /api/dashboard` | Dynamic command-centre metrics and activity | Any authenticated role |
| `GET, POST /api/devices` | View fleet / register device | View: any, create: administrator |
| `PATCH /api/devices/{id}` | Change registry details | Administrator |
| `POST /api/devices/{id}/commands` | Send validated simulator command | Administrator or permitted operator |
| `GET /api/devices/{id}/readings` | Retrieve persisted synthetic readings | Any authenticated role |
| `GET /api/alerts` | Alert history | Any authenticated role |
| `POST /api/alerts/{id}/acknowledge` | Acknowledge an event | Administrator or RPF officer |
| `GET /api/incidents` | Incident list | Any authenticated role |
| `PATCH /api/incidents/{id}` | Record review status/remarks | Administrator or RPF officer |
| `GET /api/reports/inspections?format=csv|xlsx|pdf` | Export stored sessions | Any authenticated role |
| `GET, POST /api/users` | View or create authorized accounts | Administrator |

`POST /api/devices/{id}/commands` receives an `action`, and where applicable a `direction`, `speed`, or `scenario`. Supported actions include `POWER_ON`, `START_INSPECTION`, `SCAN`, `EMERGENCY`, `MOVE`, `START_MISSION`, `PAUSE_MISSION`, `RETURN_BASE`, `SET_SCENARIO`, and `RESTORE_NETWORK`.

The WebSocket endpoint is `ws://localhost:8010/ws`. It publishes `device.update`, `alert.created`, `alert.updated`, `incident.created`, and `incident.updated` packets.

