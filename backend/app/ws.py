
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..ws import manager

router = APIRouter(tags=["Live Tracking"])


@router.websocket("/api/ws/track/{code}")
async def track_socket(websocket: WebSocket, code: str):
    room = code.strip().upper()

    await websocket.accept()

    manager.join(room, websocket)

    try:
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        manager.leave(room, websocket)

    except Exception:
        manager.leave(room, websocket)
        raise
