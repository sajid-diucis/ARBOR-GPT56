from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from schemas.agent import ActionName, ExecutionPlan
from schemas.sensor import SensorEventResponse

DemoScenario = Literal["healthy-pregnancy", "moderate-risk-pregnancy", "emergency-pregnancy"]


class DemoPatientProfile(BaseModel):
    scenario: DemoScenario
    label: str
    age: int = Field(ge=18, le=55)
    pregnancyWeek: int = Field(ge=1, le=42)
    gravidaPara: str
    previousDeliveryHistory: str
    medicalHistory: list[str]
    pregnancyComplications: list[str]
    currentSymptoms: list[str]
    currentMedication: list[str]
    allergies: list[str]
    bloodPressureHistory: str
    recentClinicalNotes: str
    maternalRiskFactors: list[str]


DEMO_PATIENTS: dict[DemoScenario, DemoPatientProfile] = {
    "healthy-pregnancy": DemoPatientProfile(
        scenario="healthy-pregnancy",
        label="Healthy Pregnancy",
        age=26,
        pregnancyWeek=24,
        gravidaPara="G1P0",
        previousDeliveryHistory="No previous delivery history.",
        medicalHistory=["No known chronic medical conditions."],
        pregnancyComplications=["None documented in this demo scenario."],
        currentSymptoms=["Occasional mild fatigue; no reported danger signs."],
        currentMedication=["Iron and folic acid supplement."],
        allergies=["No known drug allergies."],
        bloodPressureHistory="Routine readings around 108/68 mmHg.",
        recentClinicalNotes=(
            "Routine antenatal visit; fetal movement reported as normal for this pregnancy."
        ),
        maternalRiskFactors=[
            "First pregnancy; otherwise no WHO/DGHS demo high-risk factor documented."
        ],
    ),
    "moderate-risk-pregnancy": DemoPatientProfile(
        scenario="moderate-risk-pregnancy",
        label="Moderate Risk Pregnancy",
        age=32,
        pregnancyWeek=30,
        gravidaPara="G2P1",
        previousDeliveryHistory=(
            "Previous term vaginal delivery; postpartum haemorrhage documented in the demo record."
        ),
        medicalHistory=["Chronic hypertension under antenatal follow-up."],
        pregnancyComplications=["Gestational hypertension under monitoring."],
        currentSymptoms=["Intermittent headache", "Mild ankle swelling"],
        currentMedication=[
            "Prescribed antihypertensive medication",
            "Iron and folic acid supplement.",
        ],
        allergies=["No known drug allergies."],
        bloodPressureHistory="Recent clinic readings between 140/90 and 148/94 mmHg.",
        recentClinicalNotes=(
            "Advised to attend scheduled blood-pressure review and report worsening symptoms."
        ),
        maternalRiskFactors=[
            "Hypertensive disorder in pregnancy",
            "Previous postpartum haemorrhage",
            "WHO/DGHS high-risk antenatal follow-up flag",
        ],
    ),
    "emergency-pregnancy": DemoPatientProfile(
        scenario="emergency-pregnancy",
        label="Emergency Pregnancy",
        age=38,
        pregnancyWeek=34,
        gravidaPara="G3P1+1",
        previousDeliveryHistory=(
            "Previous emergency Caesarean delivery for severe pre-eclampsia; "
            "one prior early pregnancy loss."
        ),
        medicalHistory=["Chronic hypertension", "Iron-deficiency anaemia under treatment."],
        pregnancyComplications=[
            "Gestational hypertension",
            "Reduced fetal movement reported in this demo scenario.",
        ],
        currentSymptoms=[
            "Chest pain",
            "Dizziness",
            "Shortness of breath",
            "Reduced fetal movement",
        ],
        currentMedication=["Prescribed antihypertensive medication", "Iron supplement."],
        allergies=["No known drug allergies."],
        bloodPressureHistory="Most recent clinic reading 160/110 mmHg in the demo record.",
        recentClinicalNotes=(
            "Urgent facility assessment was advised for worsening symptoms "
            "and reduced fetal movement."
        ),
        maternalRiskFactors=[
            "Maternal age above 35 years",
            "Chronic and gestational hypertension",
            "Previous Caesarean delivery",
            "Reduced fetal movement",
            "WHO/DGHS maternal danger-sign referral context",
        ],
    ),
}


class AssessmentContext(BaseModel):
    patient: DemoPatientProfile
    currentSensors: SensorEventResponse
    clinicalGuidance: list[str]
    cloudMode: Literal["CLOUD", "OFFLINE"]
    recentSensorEvents: list[SensorEventResponse]
    additionalInformation: list[str] = Field(default_factory=list)


class ClinicalAssessment(BaseModel):
    riskLevel: Literal["LOW", "MODERATE", "HIGH", "EMERGENCY"]
    confidence: int = Field(ge=0, le=100)
    summary: str = Field(min_length=1, max_length=500)
    reasoningSteps: list[str] = Field(min_length=3, max_length=5)
    evidence: list[str] = Field(min_length=2, max_length=6)
    recommendation: str = Field(min_length=1, max_length=500)
    recommendedActions: list[ActionName] = Field(min_length=1, max_length=4)


class ClinicalAssessmentResponse(BaseModel):
    assessment: ClinicalAssessment
    inputContext: AssessmentContext
    generatedAt: datetime
    plan: ExecutionPlan
