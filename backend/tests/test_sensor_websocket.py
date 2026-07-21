from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

import app.main as main


def test_sensor_websocket_broadcasts_events(monkeypatch, test_engine: Engine) -> None:
    monkeypatch.setattr(main, "get_engine", lambda: test_engine)
    monkeypatch.setattr(main, "get_session_factory", lambda: sessionmaker(test_engine))
    with TestClient(main.app) as client:
        with client.websocket_connect("/ws/sensors") as websocket:
            message = websocket.receive_json()

    assert message["type"] == "sensor_event"
    assert message["payload"]["patientId"] == "patient-demo-001"
