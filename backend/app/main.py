from __future__ import annotations
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, operations
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.services.seed import seed_reference_data
from app.services.simulation import simulator_loop
from app.websocket.manager import manager

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    task = asyncio.create_task(simulator_loop(settings.telemetry_interval_seconds))
    yield
    task.cancel()


app = FastAPI(title="RAILGUARD API", version="0.1.0", description="Centralized software-only railway security simulation platform.", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router, prefix="/api")
app.include_router(operations.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "service": "RAILGUARD", "simulation_only": True}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await websocket.send_json({"type": "system.connected", "payload": {"simulation_only": True}})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)


# In the single-service Render image, this folder contains the Vite build. API
# and WebSocket routes above remain authoritative; all other routes load the SPA.
static_dir = Path(__file__).resolve().parent / "static"
assets_dir = static_dir / "assets"
if assets_dir.is_dir():
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    async def frontend(path: str):
        candidate = static_dir / path
        if path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(static_dir / "index.html")
