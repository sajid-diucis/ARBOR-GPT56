from models.sensor_event import SensorEvent
from schemas.assessment import DEMO_PATIENTS, AssessmentContext, DemoScenario
from schemas.sensor import SensorEventResponse


class AssessmentContextBuilder:
    """Combines a selected demo profile with only persisted live sensor data."""

    _clinical_guidance = [
        (
            "WHO antenatal guidance: evaluate pregnancy danger signs and maternal vital signs; "
            "changes in fetal movement, severe headache, visual symptoms, abdominal pain, "
            "chest pain, "
            "breathing difficulty, or fever need prompt clinical assessment."
        ),
        (
            "DGHS maternal-care demo context: document high-risk pregnancy factors and arrange "
            "appropriate facility assessment or referral for danger signs."
        ),
        "Decision support only: do not diagnose or invent information beyond this context.",
    ]

    def build(
        self,
        event: SensorEvent,
        scenario: DemoScenario,
        cloud_mode: str,
        recent_events: list[SensorEvent],
    ) -> AssessmentContext:
        return AssessmentContext(
            patient=DEMO_PATIENTS[scenario],
            currentSensors=SensorEventResponse.model_validate(event),
            clinicalGuidance=self._clinical_guidance,
            cloudMode=cloud_mode,
            recentSensorEvents=[SensorEventResponse.model_validate(item) for item in recent_events],
        )
