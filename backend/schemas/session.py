from typing import Literal

from pydantic import BaseModel

from schemas.agent import ExecutionPlan
from schemas.assessment import ClinicalAssessment


class CurrentSessionResponse(BaseModel):
    emergencyStatus: Literal["ACTIVE", "RECOVERING"]
    assessment: ClinicalAssessment
    plannerStatus: ExecutionPlan
    approvalStatus: Literal["PENDING", "WAITING_APPROVAL", "NOT_REQUIRED"]
    latestTimeline: list[str]
    offlineStatus: dict[str, object]
