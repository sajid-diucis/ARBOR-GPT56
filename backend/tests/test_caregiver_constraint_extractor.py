from schemas.agent import CaregiverConstraints, CaregiverMessageUnderstanding
from services.caregiver_constraint_extractor import CaregiverConstraintExtractor


class StubOpenAIClient:
    def create_json_completion(self, _: str, message: str) -> str:
        assert message == "Female doctor under 800, no ambulance"
        return """{
            "constraints": {
                "approval": true,
                "maxFee": 800,
                "preferredHospital": null,
                "avoidHospital": null,
                "doctorGender": "Female",
                "preferredArea": null,
                "availability": "Available",
                "ambulanceAllowed": false
            },
            "requestedActions": ["find_doctor"],
            "acknowledgement": "Understood. Female doctor search under 800 BDT."
        }"""


def test_understands_constraints_and_actions_from_the_caregiver_message() -> None:
    understanding = CaregiverConstraintExtractor(StubOpenAIClient()).understand(
        "Female doctor under 800, no ambulance"
    )
    assert understanding == CaregiverMessageUnderstanding(
        constraints=CaregiverConstraints(
            approval=True,
            maxFee=800,
            doctorGender="Female",
            availability="Available",
            ambulanceAllowed=False,
        ),
        requestedActions=["find_doctor"],
        acknowledgement="Understood. Female doctor search under 800 BDT.",
    )
