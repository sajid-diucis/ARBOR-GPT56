import asyncio

from fastapi import WebSocket


class CaregiverChatTool:
    """Delivers live approval requests to connected caregiver dashboards."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._pending: dict[str, asyncio.Future[str]] = {}
        self._doctor_pending: dict[str, asyncio.Future[dict[str, str]]] = {}

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, event_type: str, payload: dict[str, object]) -> None:
        disconnected: list[WebSocket] = []
        for connection in self._connections:
            try:
                await connection.send_json({"type": event_type, "payload": payload})
            except RuntimeError:
                disconnected.append(connection)
        for connection in disconnected:
            self.disconnect(connection)

    async def request_approval(self, plan_id: str, message: str) -> str:
        future = asyncio.get_running_loop().create_future()
        self._pending[plan_id] = future
        await self.broadcast("approval_requested", {"planId": plan_id, "message": message})
        try:
            return await future
        finally:
            self._pending.pop(plan_id, None)

    async def respond(self, plan_id: str, message: str) -> bool:
        pending = self._pending.get(plan_id)
        await self.broadcast("caregiver_message", {"planId": plan_id, "message": message})
        if pending is None or pending.done():
            return False
        pending.set_result(message)
        return True

    def is_waiting_for_approval(self, plan_id: str) -> bool:
        pending = self._pending.get(plan_id)
        return pending is not None and not pending.done()

    def dismiss_approval_for_replan(self, plan_id: str) -> bool:
        pending = self._pending.get(plan_id)
        if pending is None or pending.done():
            return False
        pending.set_result("__REPLANNED__")
        return True

    async def request_doctor_review(
        self, plan_id: str, payload: dict[str, object]
    ) -> dict[str, str]:
        future = asyncio.get_running_loop().create_future()
        self._doctor_pending[plan_id] = future
        await self.broadcast("doctor_review_requested", {"planId": plan_id, **payload})
        try:
            return await future
        finally:
            self._doctor_pending.pop(plan_id, None)

    async def respond_doctor_review(self, plan_id: str, response: str, notes: str = "") -> bool:
        pending = self._doctor_pending.get(plan_id)
        if pending is None or pending.done():
            return False
        pending.set_result({"response": response, "notes": notes})
        await self.broadcast(
            "doctor_response", {"planId": plan_id, "response": response, "notes": notes}
        )
        return True


caregiver_chat_tool = CaregiverChatTool()


def get_caregiver_chat_tool() -> CaregiverChatTool:
    return caregiver_chat_tool
