from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.dependencies import get_database_session
from repositories.sensor_events import SensorEventRepository
from schemas.sensor import SensorEventResponse

router = APIRouter(prefix="/sensor", tags=["sensor"])
repository = SensorEventRepository()


@router.get("/latest", response_model=SensorEventResponse)
def latest_sensor_event(session: Session = Depends(get_database_session)) -> SensorEventResponse:
    event = repository.latest(session)
    if event is None:
        raise HTTPException(status_code=404, detail="No sensor events are available.")
    return SensorEventResponse.model_validate(event)


@router.get("/history", response_model=list[SensorEventResponse])
def sensor_history(session: Session = Depends(get_database_session)) -> list[SensorEventResponse]:
    return [SensorEventResponse.model_validate(event) for event in repository.history(session)]
