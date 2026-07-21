from fastapi import WebSocket

from models.sensor_event import SensorEvent
from schemas.sensor import SensorEventResponse


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast_sensor_event(self, event: SensorEvent) -> None:
        payload = {
            "type": "sensor_event",
            "payload": SensorEventResponse.model_validate(event).model_dump(
                mode="json", by_alias=True
            ),
        }
        disconnected: list[WebSocket] = []
        for connection in self._connections:
            try:
                await connection.send_json(payload)
            except RuntimeError:
                disconnected.append(connection)
        for connection in disconnected:
            self.disconnect(connection)


connection_manager = ConnectionManager()
