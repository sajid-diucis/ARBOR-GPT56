from models.sensor_event import SensorEvent
from schemas.cloud_status import CloudStatus
from services.offline_continuity_manager import get_offline_continuity_manager
from services.openai_client import OpenAIClient, get_openai_client


class CloudDecisionManager:
    """Selects the cloud or offline route from the existing OpenAI health check."""

    def __init__(self, openai_client: OpenAIClient | None = None) -> None:
        self._openai_client = openai_client or get_openai_client()

    def decide(self, _event: SensorEvent, simulate_api_failure: bool = False) -> CloudStatus:
        if simulate_api_failure or get_offline_continuity_manager().is_offline:
            return CloudStatus(
                mode="OFFLINE",
                apiReachable=False,
                latencyMs=None,
                retryCount=2,
            )

        health = self._openai_client.check_connection()
        return CloudStatus(
            mode="CLOUD" if health.connected else "OFFLINE",
            apiReachable=health.connected,
            latencyMs=health.latency_ms,
            retryCount=health.retry_count,
        )


def get_cloud_decision_manager() -> CloudDecisionManager:
    return CloudDecisionManager()
