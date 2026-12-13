from fastapi import WebSocket, WebSocketDisconnect


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: dict[str, set[WebSocket]] = {}

    async def join(self, room: str, websocket: WebSocket) -> None:
        self.active_connections.setdefault(room, set()).add(websocket)

    async def leave(self, room: str, websocket: WebSocket) -> None:
        connections = self.active_connections.get(room)
        if connections is None:
            return

        connections.discard(websocket)
        if not connections:
            del self.active_connections[room]

    async def broadcast(self, room: str, message: dict[str, str]) -> None:
        connections = self.active_connections.get(room)
        if not connections:
            return

        disconnected = []
        for websocket in tuple(connections):
            try:
                await websocket.send_json(message)
            except WebSocketDisconnect:
                disconnected.append(websocket)

        for websocket in disconnected:
            await self.leave(room, websocket)


manager = ConnectionManager()
