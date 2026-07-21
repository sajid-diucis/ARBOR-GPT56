from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from schemas.agent import ExecutionPlan
from schemas.assessment import AssessmentContext, ClinicalAssessment, DemoScenario


@dataclass
class EmergencySession:
    id: str
    scenario: DemoScenario
    assessment: ClinicalAssessment
    context: AssessmentContext
    plan: ExecutionPlan
    status: str = "ACTIVE"
    planner_version: int = 1
    execution_version: int = 1
    active_execution_version: int | None = None
    last_updated: datetime = field(default_factory=lambda: datetime.now(UTC))


class EmergencySessionManager:
    """Owns the single evolving emergency session for the hackathon demonstration."""

    def __init__(self) -> None:
        self._session: EmergencySession | None = None
        self._normal_monitoring_seen_after_close = False

    def current(self) -> EmergencySession | None:
        return self._session

    def reset(self) -> None:
        """Clears in-memory demo state for an isolated test or a fresh runtime."""
        self._session = None
        self._normal_monitoring_seen_after_close = False

    def get_or_start(
        self,
        scenario: DemoScenario,
        assessment: ClinicalAssessment,
        context: AssessmentContext,
        plan: ExecutionPlan,
    ) -> tuple[EmergencySession, bool]:
        existing = self._session
        if existing and existing.status in {"ACTIVE", "RECOVERING"}:
            self.update_evidence(context)
            return existing, False
        if existing and not self._normal_monitoring_seen_after_close:
            return existing, False
        session = EmergencySession(
            id=str(uuid4()), scenario=scenario, assessment=assessment, context=context, plan=plan
        )
        self._session = session
        self._normal_monitoring_seen_after_close = False
        self._sync_plan(session, "Emergency session created.")
        return session, True

    def observe_normal_monitoring(self) -> None:
        if self._session and self._session.status in {"COMPLETED", "CANCELLED"}:
            self._normal_monitoring_seen_after_close = True

    def update_evidence(self, context: AssessmentContext) -> None:
        session = self._require_current()
        session.context = context
        session.last_updated = datetime.now(UTC)
        session.plan.latestEvidenceTimestamp = context.currentSensors.timestamp.isoformat()
        session.plan.executionGraph.append("Latest sensor evidence updated in the active session.")

    def should_reassess(self, context: AssessmentContext) -> bool:
        session = self._require_current()
        previous = session.context.currentSensors
        current = context.currentSensors
        return (
            current.heart_rate >= previous.heart_rate + 8
            or current.temperature >= previous.temperature + 0.4
            or current.emg_score >= previous.emg_score + 0.1
        )

    def apply_reassessment(
        self, assessment: ClinicalAssessment, context: AssessmentContext
    ) -> EmergencySession:
        session = self._require_current()
        session.assessment = assessment
        session.context = context
        self.advance_plan(session.plan, "New sensor evidence triggered reassessment.")
        session.plan.executionGraph.append("Latest assessment updated without creating a new plan.")
        return session

    def advance_plan(self, plan: ExecutionPlan, reason: str) -> int:
        session = self._require_current()
        if plan.sessionId != session.id:
            return plan.plannerVersion
        session.planner_version += 1
        session.execution_version += 1
        session.last_updated = datetime.now(UTC)
        self._sync_plan(session, reason)
        return session.planner_version

    def is_current_execution(self, plan: ExecutionPlan, execution_version: int) -> bool:
        session = self._session
        return bool(
            session
            and session.id == plan.sessionId
            and session.status in {"ACTIVE", "RECOVERING"}
            and session.execution_version == execution_version
        )

    def begin_execution(self, plan: ExecutionPlan, execution_version: int) -> bool:
        if not self.is_current_execution(plan, execution_version):
            return False
        session = self._require_current()
        if session.active_execution_version == execution_version:
            return False
        session.active_execution_version = execution_version
        return True

    def finish_execution(self, plan: ExecutionPlan, execution_version: int) -> None:
        session = self._session
        if (
            session
            and session.id == plan.sessionId
            and session.active_execution_version == execution_version
        ):
            session.active_execution_version = None

    def complete(self, plan: ExecutionPlan) -> None:
        session = self._session
        if session and session.id == plan.sessionId:
            session.status = "COMPLETED"
            session.last_updated = datetime.now(UTC)
            self._sync_plan(session, "Emergency session completed.")

    def cancel(self, plan: ExecutionPlan) -> None:
        session = self._session
        if session and session.id == plan.sessionId:
            session.status = "CANCELLED"
            session.last_updated = datetime.now(UTC)
            self._sync_plan(session, "Emergency session cancelled.")

    def mark_recovery(self, active: bool) -> None:
        session = self._session
        if session is None or session.status in {"COMPLETED", "CANCELLED"}:
            return
        session.status = "RECOVERING" if active else "ACTIVE"
        session.last_updated = datetime.now(UTC)
        self._sync_plan(session, "Recovery workflow updated for the active session.")

    def _require_current(self) -> EmergencySession:
        if self._session is None:
            raise RuntimeError("No emergency session is active.")
        return self._session

    @staticmethod
    def _sync_plan(session: EmergencySession, event: str) -> None:
        plan = session.plan
        plan.sessionId = session.id
        plan.sessionStatus = session.status
        plan.plannerVersion = session.planner_version
        plan.executionVersion = session.execution_version
        plan.latestEvidenceTimestamp = session.context.currentSensors.timestamp.isoformat()
        plan.executionGraph.append(
            f"Session {session.id[:8]} · Plan v{session.planner_version} · {event}"
        )


emergency_session_manager = EmergencySessionManager()


def get_emergency_session_manager() -> EmergencySessionManager:
    return emergency_session_manager
