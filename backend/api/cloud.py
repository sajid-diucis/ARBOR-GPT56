from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.dependencies import get_database_session
from repositories.sensor_events import SensorEventRepository
from schemas.cloud_status import CloudStatus
from services.cloud_decision_manager import get_cloud_decision_manager
from services.offline_continuity_manager import get_offline_continuity_manager

router = APIRouter(tags=["cloud"])
repository = SensorEventRepository()


@router.get("/cloud-status", response_model=CloudStatus)
def cloud_status(
    simulate_failure: bool = False,
    session: Session = Depends(get_database_session),
) -> CloudStatus:
    event = repository.latest(session)
    if event is None:
        raise HTTPException(status_code=404, detail="No sensor events are available.")
    return get_cloud_decision_manager().decide(event, simulate_api_failure=simulate_failure)


@router.post("/offline-mode")
async def offline_mode(enabled: bool) -> dict[str, object]:
    return await get_offline_continuity_manager().set_simulated_loss(enabled)
