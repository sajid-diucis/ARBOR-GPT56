from sqlalchemy import select
from sqlalchemy.orm import Session

from models.sensor_event import SensorEvent


class SensorEventRepository:
    def create(self, session: Session, event: SensorEvent) -> SensorEvent:
        session.add(event)
        session.commit()
        session.refresh(event)
        return event

    def latest(self, session: Session) -> SensorEvent | None:
        return session.scalar(select(SensorEvent).order_by(SensorEvent.timestamp.desc()).limit(1))

    def history(self, session: Session, limit: int = 50) -> list[SensorEvent]:
        return list(
            session.scalars(select(SensorEvent).order_by(SensorEvent.timestamp.desc()).limit(limit))
        )
