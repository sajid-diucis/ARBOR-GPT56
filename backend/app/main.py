import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.agent import router as agent_router
from api.assessment import router as assessment_router
from api.cloud import router as cloud_router
from api.sensor import router as sensor_router
from api.session import router as session_router
from core.config import get_settings
from core.database import get_engine, get_session_factory
from core.logging import configure_logging
from models.base import Base
from schemas.provider_health import HealthResponse
from services.caregiver_chat_tool import get_caregiver_chat_tool
from services.openai_client import get_openai_client
from services.sensor_simulator import get_sensor_simulator
from services.tool_executor import get_tool_executor
from websocket.manager import connection_manager

configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(get_engine())
    simulator = get_sensor_simulator()
    task = asyncio.create_task(simulator.run(get_session_factory()))
    yield
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


app = FastAPI(title="CareBridge", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(sensor_router)
app.include_router(cloud_router)
app.include_router(assessment_router)
app.include_router(agent_router)
app.include_router(session_router)


@app.get("/health")
def health() -> HealthResponse:
    with Session(get_engine()) as session:
        session.execute(text("SELECT 1"))
    return HealthResponse(ai=get_openai_client().check_connection())


@app.websocket("/ws/sensors")
async def sensor_stream(websocket: WebSocket) -> None:
    await connection_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)


@app.websocket("/ws/caregiver")
async def caregiver_stream(websocket: WebSocket) -> None:
    caregiver_chat = get_caregiver_chat_tool()
    await caregiver_chat.connect(websocket)
    try:
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "caregiver_message":
                plan_id = message.get("planId")
                content = message.get("message")
                if isinstance(plan_id, str) and isinstance(content, str) and content.strip():
                    decision = content.strip().lower()
                    is_decision = decision in {
                        "approve",
                        "approved",
                        "yes",
                        "continue",
                        "reject",
                        "decline",
                        "no",
                    }
                    if caregiver_chat.is_waiting_for_approval(plan_id) and is_decision:
                        await caregiver_chat.respond(plan_id, content.strip())
                    else:
                        await get_tool_executor().handle_caregiver_message(plan_id, content.strip())
            if message.get("type") == "doctor_response":
                plan_id = message.get("planId")
                response = message.get("response")
                notes = message.get("notes")
                if isinstance(plan_id, str) and response in {
                    "ACCEPT_CASE",
                    "NEED_MORE_INFORMATION",
                    "REJECT_CASE",
                }:
                    await caregiver_chat.respond_doctor_review(
                        plan_id, response, notes if isinstance(notes, str) else ""
                    )
    except WebSocketDisconnect:
        caregiver_chat.disconnect(websocket)
