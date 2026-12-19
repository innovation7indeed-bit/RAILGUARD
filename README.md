<<<<<<< HEAD
# RAILGUARD

RAILGUARD is a full-stack, software-only railway security operations demonstrator. It centralizes simulated handheld and quadruped detection devices, sensor readings, incidents, alerts, reports, and station monitoring. All detection outcomes are explicitly synthetic and require human verification.

## What is implemented

- FastAPI REST API, JWT authentication, role policies, validation, OpenAPI documentation, and WebSocket updates.
- Persistent SQLite local demo by default, with PostgreSQL support through `DATABASE_URL` and Alembic configuration.
- Shared server-side simulator state machine for handheld and quadruped devices: power, battery, telemetry, inspection lifecycle, scenarios, alerts, incidents, and reset behavior.
- React/TypeScript command interface with a responsive dark operations layout, live fleet status, synthetic sensor charts, Leaflet station map, incident workflow, analytics, and CSV/XLSX/PDF export.
- React Three Fiber quadruped model in a procedural 3D schematic station, manual control, basic leg animation, constrained movement, and waypoint mission state.

## Local Windows setup

Prerequisites: Python 3.12+, Node.js 20+ with npm, and optionally PostgreSQL 16+.

```powershell
Copy-Item .env.example .env

# Backend terminal
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8010
```

```powershell
# Frontend terminal, from the repository root
Set-Location frontend
npm install
npm run dev
```

Open `http://localhost:5173`. On its first run, RAILGUARD asks you to create the administrator account. It never ships with a hardcoded password. The backend API documentation is at `http://localhost:8010/docs`.

For the no-migration quick-start, the backend also initializes the schema safely on first start. Use Alembic for controlled environments and every schema change.

## PostgreSQL and Docker

Set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/railguard` in `.env` for a local PostgreSQL database, then run `alembic upgrade head` from `backend`.

For a containerized stack, change the sample passwords and JWT secret in `docker-compose.yml`, then run:

```powershell
docker compose up --build
```

The Docker configuration includes PostgreSQL and exposes the frontend on port 5173 and backend on port 8010.

## Operational notes

The bundled Tamil Nadu station coordinates are geographic station locations. Device coordinates within the 3D station are simulated, and the 3D scene is schematic rather than a surveyed site. The waypoint implementation is a demonstration route—not a claim of real autonomous navigation.

Read [architecture](documentation/architecture.md), [API documentation](documentation/api_documentation.md), [database schema](documentation/database_schema.md), and the [operator guide](documentation/user_manual.md) for details.

## One-service Render deployment

The repository includes `Dockerfile` and `render.yaml` for a simple public deployment. The Docker image builds the React application and FastAPI serves it from the same URL, so there is no separate frontend host or CORS configuration.

1. Push this repository to GitHub without `.env`, `backend/.venv312`, `frontend/node_modules`, or `backend/railguard.db`.
2. In Render, select **New → Blueprint**, connect the repository, review the proposed `railguard` web service and `railguard-db` Postgres database, then deploy the Blueprint.
3. Wait for the web service build to finish and open its generated `https://…onrender.com` URL. The first request can take around a minute after the free service has been idle.

The Blueprint generates the JWT secret and securely links the service to its Postgres database. It deliberately sets `DEMO_MODE=false`; create the first administrator from the public initialization screen. Free Render services are suitable for demonstrations only: the service sleeps after idle periods and the free Postgres database expires after 30 days.
=======
# RAILGUARD
>>>>>>> 060a0c10a74ce006b928d8c9212b04f2f10b3d6d
