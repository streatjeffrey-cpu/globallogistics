
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .routers import admin, auth, tracking
from .ws import manager

app = FastAPI(
    title="GlobalLogistics API",
    description="GlobalLogistics shipment management and tracking API",
    version="1.0.0",
)


# REGISTER API ROUTERS
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(tracking.router)


@app.get("/")
async def home():
    return {
        "status": "Server is running",
        "application": "GlobalLogistics",
    }


# LIVE TRACKING WEBSOCKET
@app.websocket("/ws/{room}")
async def websocket_endpoint(
    websocket: WebSocket,
    room: str,
):
    await websocket.accept()
    manager.join(room, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            await manager.broadcast(room, data)

    except WebSocketDisconnect:
        manager.leave(room, websocket)

    except Exception:
        manager.leave(room, websocket)
        raise

