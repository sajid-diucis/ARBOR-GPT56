import asyncio
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from models.sensor_event import SensorEvent
from repositories.sensor_events import SensorEventRepository
from schemas.assessment import DemoScenario
from services.offline_continuity_manager import get_offline_continuity_manager
from websocket.manager import connection_manager


class SensorSimulatorService:
    def __init__(self, repository: SensorEventRepository) -> None:
        self._repository = repository
        self._scenario: DemoScenario = "healthy-pregnancy"
        self._scenario_step = 0

    def set_scenario(self, scenario: DemoScenario) -> None:
        if scenario != self._scenario:
            self._scenario = scenario
            self._scenario_step = 0

    def generate(self, patient_id: str = "patient-demo-001") -> SensorEvent:
        values = self._next_values()
        return SensorEvent(
            timestamp=datetime.now(UTC),
            patient_id=patient_id,
            heart_rate=values[0],
            temperature=values[1],
            motion=values[2],
            emg_score=values[3],
        )

    def _next_values(self) -> tuple[int, float, float, float]:
        profiles = {
            "healthy-pregnancy": (
                (76, 36.7, 0.86, 0.18),
                (78, 36.8, 0.82, 0.20),
                (75, 36.7, 0.88, 0.17),
                (79, 36.9, 0.80, 0.22),
            ),
            "moderate-risk-pregnancy": (
                (104, 38.9, 0.30, 0.62),
                (110, 38.3, 0.16, 0.75),
                (116, 38.8, 0.10, 0.83),
                (122, 39.0, 0.07, 0.88),
            ),
            "emergency-pregnancy": (
                (125, 38.9, 0.30, 0.72),
                (132, 38.3, 0.16, 0.81),
                (138, 39.4, 0.06, 0.90),
                (145, 39.4, 0.02, 0.99),
            ),
        }
        profile = profiles[self._scenario]
        values = profile[min(self._scenario_step, len(profile) - 1)]
        self._scenario_step += 1
        return values

    async def generate_and_broadcast(self, session: Session) -> SensorEvent:
        event = self._repository.create(session, self.generate())
        await connection_manager.broadcast_sensor_event(event)
        await get_offline_continuity_manager().cache_sensor_event(event)
        return event

    async def run(self, session_factory: Callable[[], Session]) -> None:
        while True:
            with session_factory() as session:
                await self.generate_and_broadcast(session)
            await asyncio.sleep(2)


sensor_simulator = SensorSimulatorService(SensorEventRepository())


def get_sensor_simulator() -> SensorSimulatorService:
    return sensor_simulator
