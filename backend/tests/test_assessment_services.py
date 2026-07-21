import json
from datetime import UTC, datetime

import pytest

from models.sensor_event import SensorEvent
from schemas.assessment import DEMO_PATIENTS, ClinicalAssessment
from services.assessment_context_builder import AssessmentContextBuilder
from services.assessment_service import AssessmentResponseError, AssessmentService


class StubOpenAIClient:
    def __init__(self, response: str) -> None:
        self._response = response
        self.calls = 0

    def create_json_completion(self, _: str, __: str, validator=None):
        self.calls += 1
        return validator(self._response) if validator else self._response


def persisted_sensor_event() -> SensorEvent:
    now = datetime.now(UTC)
    return SensorEvent(
        id=1,
        timestamp=now,
        patient_id="patient-demo-001",
        heart_rate=92,
        temperature=37.2,
        motion=0.3,
        emg_score=0.7,
        created_at=now,
    )


def test_context_builder_keeps_missing_sensor_history_empty() -> None:
    context = AssessmentContextBuilder().build(
        persisted_sensor_event(),
        "healthy-pregnancy",
        "CLOUD",
        [],
    )

    assert context.patient == DEMO_PATIENTS["healthy-pregnancy"]
    assert context.recentSensorEvents == []
    assert context.currentSensors.heart_rate == 92


def test_assessment_service_returns_valid_structured_assessment() -> None:
    context = AssessmentContextBuilder().build(
        persisted_sensor_event(),
        "moderate-risk-pregnancy",
        "CLOUD",
        [],
    )
    response = json.dumps(
        {
            "riskLevel": "MODERATE",
            "confidence": 86,
            "summary": "Supplied context shows a monitored high-risk pregnancy profile.",
            "reasoningSteps": [
                "Review current sensor values.",
                "Review hypertension context.",
                "Use supplied guidance.",
            ],
            "evidence": ["Demo Patient Profile", "Current Sensor Data"],
            "recommendation": "Continue clinician-led assessment using the supplied guidance.",
            "recommendedActions": ["find_doctor", "generate_report"],
        }
    )
    client = StubOpenAIClient(response)

    assessment = AssessmentService(client).assess(context)

    assert isinstance(assessment, ClinicalAssessment)
    assert assessment.riskLevel == "MODERATE"
    assert client.calls == 1


def test_assessment_service_handles_invalid_openai_response_safely() -> None:
    context = AssessmentContextBuilder().build(
        persisted_sensor_event(),
        "emergency-pregnancy",
        "CLOUD",
        [],
    )

    with pytest.raises(AssessmentResponseError):
        AssessmentService(StubOpenAIClient("not-json")).assess(context)
