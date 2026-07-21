from datetime import UTC, datetime

from models.sensor_event import SensorEvent
from schemas.provider_health import AiProviderHealth
from services.cloud_decision_manager import CloudDecisionManager


class StubOpenAIClient:
    def __init__(self, health: AiProviderHealth) -> None:
        self._health = health
        self.calls = 0

    def check_connection(self) -> AiProviderHealth:
        self.calls += 1
        return self._health


def sensor_event() -> SensorEvent:
    return SensorEvent(
        timestamp=datetime.now(UTC),
        patient_id="patient-demo-001",
        heart_rate=72,
        temperature=36.8,
        motion=0.2,
        emg_score=0.5,
    )


def test_reachable_api_selects_cloud_mode() -> None:
    client = StubOpenAIClient(
        AiProviderHealth(
            connected=True,
            latency_ms=18,
            configuration_valid=True,
            retry_count=0,
            current_mode="online",
            internet="online",
            api_reachable=True,
        )
    )

    status = CloudDecisionManager(client).decide(sensor_event())

    assert status.mode == "CLOUD"
    assert status.apiReachable is True
    assert status.latencyMs == 18
    assert status.retryCount == 0


def test_failed_api_selects_offline_after_three_attempts() -> None:
    client = StubOpenAIClient(
        AiProviderHealth(
            connected=False,
            latency_ms=None,
            configuration_valid=True,
            retry_count=2,
            current_mode="offline",
            internet="offline",
            api_reachable=False,
            error_type="timeout",
        )
    )

    status = CloudDecisionManager(client).decide(sensor_event())

    assert status.mode == "OFFLINE"
    assert status.apiReachable is False
    assert status.retryCount == 2
    assert client.calls == 1


def test_simulated_api_failure_returns_offline_without_provider_call() -> None:
    client = StubOpenAIClient(
        AiProviderHealth(
            connected=True,
            latency_ms=18,
            configuration_valid=True,
            retry_count=0,
            current_mode="online",
            internet="online",
            api_reachable=True,
        )
    )

    status = CloudDecisionManager(client).decide(sensor_event(), simulate_api_failure=True)

    assert status.mode == "OFFLINE"
    assert status.apiReachable is False
    assert status.retryCount == 2
    assert client.calls == 0
