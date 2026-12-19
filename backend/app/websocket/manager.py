from __future__ import annotations
import asyncio
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.connections.discard(websocket)

    async def broadcast(self, event_type: str, payload: dict) -> None:
        packet = {"type": event_type, "payload": payload}
        stale: list[WebSocket] = []
        for connection in self.connections.copy():
            try:
                await connection.send_json(packet)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


manager = ConnectionManager()

