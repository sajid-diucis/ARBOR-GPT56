import asyncio

from fastapi import APIRouter, HTTPException

from schemas.agent import ExecutionPlan
from services.emergency_session_manager import get_emergency_session_manager
from services.planner import get_planner
from services.tool_executor import get_tool_executor

router = APIRouter(tags=["agent"])


@router.post("/agent-runs/{plan_id}", response_model=ExecutionPlan)
async def start_agent_run(plan_id: str) -> ExecutionPlan:
    run = get_planner().get_run(plan_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Execution plan was not found.")
    plan, assessment, context = run
    active_session = get_emergency_session_manager().current()
    if plan.sessionId and (
        active_session is None
        or active_session.id != plan.sessionId
        or active_session.status not in {"ACTIVE", "RECOVERING"}
    ):
        raise HTTPException(
            status_code=409, detail="Execution plan is no longer the active session."
        )
    if plan.status != "PENDING":
        raise HTTPException(status_code=409, detail="Execution plan has already started.")
    asyncio.create_task(get_tool_executor().execute(plan, assessment, context))
    return plan
