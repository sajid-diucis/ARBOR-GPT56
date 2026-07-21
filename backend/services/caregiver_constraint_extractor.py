from schemas.agent import CaregiverMessageUnderstanding
from services.openai_client import OpenAIClient, get_openai_client

UNDERSTANDING_PROMPT = """Understand one caregiver message for an active maternal emergency plan.
Return valid JSON only with exactly these keys: constraints, requestedActions, acknowledgement.
constraints must contain only approval, maxFee, preferredHospital, avoidHospital, doctorGender,
preferredArea, availability, ambulanceAllowed, using null for unspecified values. requestedActions
must be a list containing only find_doctor, find_ambulance, generate_report, notify_husband.
Include find_ambulance only when the caregiver explicitly requests ambulance transport. Include
find_doctor when a caregiver asks to find or change a doctor. acknowledgement must be a concise,
plain-language confirmation of the understood request; do not diagnose, plan beyond the requested
actions, or invent facts."""

DOCTOR_FEEDBACK_PROMPT = """Turn one doctor instruction into a concise caregiver-facing message.
Use only the supplied instruction. Do not diagnose, add clinical advice, or invent details.
Start with 'Doctor requested:' and use short, understandable sentences. Return plain text only."""


class CaregiverConstraintExtractor:
    """Uses the existing OpenAI client solely to turn one caregiver message into constraints."""

    def __init__(self, openai_client: OpenAIClient | None = None) -> None:
        self._openai_client = openai_client or get_openai_client()

    def understand(
        self, message: str, execution_context: str = ""
    ) -> CaregiverMessageUnderstanding:
        try:
            prompt = UNDERSTANDING_PROMPT
            if execution_context:
                prompt = f"{prompt}\n\nCurrent execution state:\n{execution_context}"
            response = self._openai_client.create_json_completion(prompt, message)
            return CaregiverMessageUnderstanding.model_validate_json(response)
        except Exception:
            return CaregiverMessageUnderstanding(
                acknowledgement=(
                    "I could not identify an actionable request. Please clarify your preference."
                )
            )

    def summarize_doctor_feedback(self, message: str) -> str:
        try:
            response = self._openai_client.create_json_completion(DOCTOR_FEEDBACK_PROMPT, message)
            if isinstance(response, str) and response.strip():
                return response.strip()
        except Exception:
            pass
        return "Doctor feedback was recorded. Please review the requested information."


def get_caregiver_constraint_extractor() -> CaregiverConstraintExtractor:
    return CaregiverConstraintExtractor()
