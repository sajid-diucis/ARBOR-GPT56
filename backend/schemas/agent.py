from typing import Literal

from pydantic import BaseModel, Field

ActionName = Literal["find_doctor", "find_ambulance", "generate_report", "notify_husband"]
TaskStatus = Literal["PENDING", "RUNNING", "COMPLETED", "FAILED", "WAITING_APPROVAL", "DECLINED"]
PlanStatus = Literal["PENDING", "RUNNING", "WAITING_APPROVAL", "OFFLINE", "COMPLETED", "DECLINED"]
SessionStatus = Literal["PREVIEW", "ACTIVE", "RECOVERING", "COMPLETED", "CANCELLED"]
DoctorReviewStatus = Literal[
    "PENDING", "WAITING", "ACCEPTED", "NEEDS_INFORMATION", "UPDATED", "REJECTED"
]


class CaregiverConstraints(BaseModel):
    approval: bool | None = None
    maxFee: int | None = Field(default=None, ge=0)
    preferredHospital: str | None = None
    avoidHospital: str | None = None
    doctorGender: Literal["Female", "Male"] | None = None
    preferredArea: str | None = None
    availability: Literal["Available", "Any"] | None = None
    ambulanceAllowed: bool | None = None


class CaregiverMessageUnderstanding(BaseModel):
    constraints: CaregiverConstraints = Field(default_factory=CaregiverConstraints)
    requestedActions: list[ActionName] = Field(default_factory=list)
    acknowledgement: str = ""


class PlanTask(BaseModel):
    action: ActionName
    status: TaskStatus = "PENDING"
    result: str | None = None


class ExecutionPlan(BaseModel):
    id: str
    goal: str
    owner: Literal["AI Agent"] = "AI Agent"
    status: PlanStatus = "PENDING"
    tasks: list[PlanTask]
    currentTask: str | None = None
    alternativeStrategy: str | None = None
    currentConstraints: CaregiverConstraints = Field(default_factory=CaregiverConstraints)
    executionGraph: list[str] = Field(default_factory=list)
    selectedDoctor: str | None = None
    rejectedDoctors: list[str] = Field(default_factory=list)
    doctorReviewStatus: DoctorReviewStatus = "PENDING"
    sessionId: str | None = None
    sessionStatus: SessionStatus = "PREVIEW"
    plannerVersion: int = Field(default=0, ge=0)
    executionVersion: int = Field(default=0, ge=0)
    latestEvidenceTimestamp: str | None = None


class ToolResult(BaseModel):
    success: bool
    summary: str
    data: dict[str, str | int | float | bool | None] = Field(default_factory=dict)
