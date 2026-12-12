from fastapi import WebSocket


class ConnectionManager:

    def __init__(self):
        self.rooms = {}

    def join(self, room: str, ws: WebSocket):
        self.rooms.setdefault(room, set()).add(ws)

    def leave(self, room: str, ws: WebSocket):
        self.rooms.get(room, set()).discard(ws)

        if room in self.rooms and not self.rooms[room]:
            del self.rooms[room]

    async def broadcast(self, room: str, message: dict):
        dead = []

        for ws in list(self.rooms.get(room, set())):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)

        for ws in dead:
            self.leave(room, ws)


manager = ConnectionManager()
