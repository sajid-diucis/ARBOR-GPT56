from sqlalchemy import Engine
from sqlalchemy.orm import Session

from repositories.sensor_events import SensorEventRepository
from services.sensor_simulator import SensorSimulatorService


def test_sensor_generation_persists_event(test_engine: Engine) -> None:
    simulator = SensorSimulatorService(SensorEventRepository())

    with Session(test_engine) as session:
        event = simulator.generate()
        stored = SensorEventRepository().create(session, event)

        assert stored.id is not None
        assert 66 <= stored.heart_rate <= 92
        assert 36.4 <= stored.temperature <= 37.2
        assert SensorEventRepository().latest(session) is not None


def test_emergency_sensor_values_progressively_worsen() -> None:
    simulator = SensorSimulatorService(SensorEventRepository())
    simulator.set_scenario("emergency-pregnancy")

    events = [simulator.generate() for _ in range(4)]

    assert [event.heart_rate for event in events] == [125, 132, 138, 145]
    assert [event.temperature for event in events] == [38.9, 38.3, 39.4, 39.4]
    assert [event.motion for event in events] == [0.30, 0.16, 0.06, 0.02]
    assert [event.emg_score for event in events] == [0.72, 0.81, 0.90, 0.99]
