from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from .ws import manager

app = FastAPI()


@app.get("/")
async def home():
    return {"status": "Server is running"}


@app.websocket("/ws/{room}")
async def websocket_endpoint(websocket: WebSocket, room: str):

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
