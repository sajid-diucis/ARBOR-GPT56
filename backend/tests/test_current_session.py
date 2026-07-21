from datetime import UTC, datetime

from fastapi.testclient import TestClient

import api.session as session_api
import app.main as main
from models.sensor_event import SensorEvent
from schemas.assessment import ClinicalAssessment
from services.assessment_context_builder import AssessmentContextBuilder
from services.emergency_session_manager import EmergencySessionManager
from services.planner import Planner


class OfflineSnapshot:
    def snapshot(self) -> dict[str, object]:
        return {"offline": False, "networkState": "ONLINE", "eventCount": 0, "timeline": []}


def _active_session() -> EmergencySessionManager:
    now = datetime.now(UTC)
    context = AssessmentContextBuilder().build(
        SensorEvent(
            id=1,
            timestamp=now,
            patient_id="patient-demo-001",
            heart_rate=135,
            temperature=38.8,
            motion=0.1,
            emg_score=0.9,
            created_at=now,
        ),
        "emergency-pregnancy",
        "CLOUD",
        [],
    )
    assessment = ClinicalAssessment(
        riskLevel="EMERGENCY",
        confidence=94,
        summary="Emergency evidence requires urgent review.",
        reasoningSteps=["Sensors reviewed.", "Profile reviewed.", "Guidance reviewed."],
        evidence=["Current Sensor Data", "Demo Patient Profile"],
        recommendation="Seek urgent clinician-led assessment.",
        recommendedActions=["find_doctor"],
    )
    planner = Planner()
    plan = planner.create_plan(assessment, context)
    plan.status = "WAITING_APPROVAL"
    manager = EmergencySessionManager()
    manager.get_or_start("emergency-pregnancy", assessment, context, plan)
    return manager


def test_current_session_returns_active_snapshot(monkeypatch) -> None:
    manager = _active_session()
    monkeypatch.setattr(session_api, "get_emergency_session_manager", lambda: manager)
    monkeypatch.setattr(session_api, "get_offline_continuity_manager", OfflineSnapshot)

    response = TestClient(main.app).get("/api/session/current")

    assert response.status_code == 200
    body = response.json()
    assert body["emergencyStatus"] == "ACTIVE"
    assert body["assessment"]["riskLevel"] == "EMERGENCY"
    assert body["plannerStatus"]["id"] == manager.current().plan.id
    assert body["approvalStatus"] == "WAITING_APPROVAL"
    assert body["latestTimeline"]
    assert body["offlineStatus"]["networkState"] == "ONLINE"


def test_current_session_returns_not_found_when_no_session_exists(monkeypatch) -> None:
    manager = EmergencySessionManager()
    monkeypatch.setattr(session_api, "get_emergency_session_manager", lambda: manager)

    response = TestClient(main.app).get("/api/session/current")

    assert response.status_code == 404
