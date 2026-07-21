from fastapi.testclient import TestClient
from sqlalchemy import Engine

import app.main as main
from schemas.provider_health import AiProviderHealth


class StubOpenAIClient:
    def check_connection(self) -> AiProviderHealth:
        return AiProviderHealth(
            connected=True,
            latency_ms=12,
            configuration_valid=True,
            retry_count=0,
            current_mode="online",
            internet="online",
            api_reachable=True,
        )


def test_health_returns_ok(monkeypatch, test_engine: Engine) -> None:
    monkeypatch.setattr(main, "get_engine", lambda: test_engine)
    monkeypatch.setattr(main, "get_openai_client", StubOpenAIClient)
    client = TestClient(main.app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["database"] == "connected"
    assert response.json()["ai"]["connected"] is True
    assert "api_key" not in response.json()["ai"]
