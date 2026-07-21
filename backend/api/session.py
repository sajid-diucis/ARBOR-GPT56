from fastapi import APIRouter, HTTPException

from schemas.session import CurrentSessionResponse
from services.emergency_session_manager import get_emergency_session_manager
from services.offline_continuity_manager import get_offline_continuity_manager

router = APIRouter(prefix="/api/session", tags=["session"])


@router.get("/current", response_model=CurrentSessionResponse)
def current_session() -> CurrentSessionResponse:
    """Returns the one active emergency snapshot used to hydrate a dashboard."""
    session = get_emergency_session_manager().current()
    if session is None or session.status not in {"ACTIVE", "RECOVERING"}:
        raise HTTPException(status_code=404, detail="No active emergency session.")

    plan = session.plan
    approval_status = "WAITING_APPROVAL" if plan.status == "WAITING_APPROVAL" else "PENDING"
    if plan.status in {"COMPLETED", "DECLINED"}:
        approval_status = "NOT_REQUIRED"
    return CurrentSessionResponse(
        emergencyStatus=session.status,
        assessment=session.assessment,
        plannerStatus=plan,
        approvalStatus=approval_status,
        latestTimeline=plan.executionGraph[-20:],
        offlineStatus=get_offline_continuity_manager().snapshot(),
    )
