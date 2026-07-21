import json

from schemas.assessment import AssessmentContext, ClinicalAssessment
from services.openai_client import OpenAIClient, get_openai_client

SYSTEM_PROMPT = """You are a maternal clinical decision-support assistant for a hackathon demo.
Use only the supplied context. Follow the supplied WHO and DGHS guidance context.
Do not diagnose, do not invent patient history, and do not claim certainty.
Return valid JSON only with exactly these keys: riskLevel, confidence, summary,
reasoningSteps, evidence, recommendation, recommendedActions.
riskLevel must be LOW, MODERATE, HIGH, or EMERGENCY. confidence must be an integer from 0 to 100.
reasoningSteps must contain 3 to 5 concise, evidence-based steps.
evidence must list 2 to 6 supplied sources only.
recommendation must be a concise decision-support recommendation, not a diagnosis.
recommendedActions must be an ordered list chosen only from find_doctor, find_ambulance,
generate_report, notify_husband. Select actions appropriate to the supplied context; do not
include actions that are not justified by the assessment. For supplied emergency maternal
danger-sign context, order the appropriate actions as find_doctor, notify_husband,
generate_report, find_ambulance so the caregiver approval happens before downstream action."""


class AssessmentResponseError(Exception):
    pass


class AssessmentService:
    """Requests one structured clinical assessment from the configured OpenAI client."""

    def __init__(self, openai_client: OpenAIClient | None = None) -> None:
        self._openai_client = openai_client or get_openai_client()

    def assess(self, context: AssessmentContext) -> ClinicalAssessment:
        context_json = json.dumps(context.model_dump(mode="json", by_alias=True))
        try:
            assessment = self._openai_client.create_json_completion(
                SYSTEM_PROMPT,
                context_json,
                validator=ClinicalAssessment.model_validate_json,
            )
            if not isinstance(assessment, ClinicalAssessment):
                raise AssessmentResponseError()
            return assessment
        except Exception:
            raise AssessmentResponseError() from None


def get_assessment_service() -> AssessmentService:
    return AssessmentService()
