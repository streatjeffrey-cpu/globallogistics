from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..ws import manager

router = APIRouter()


@router.websocket("/api/ws/track/{code}")
async def track_socket(websocket: WebSocket, code: str):
    await websocket.accept()
    room = code.strip().upper()
    await manager.join(room, websocket)
    try:
        while True:
            await websocket.receive_text()  # keeps connection open
    except WebSocketDisconnect:
        await manager.leave(room, websocket)
