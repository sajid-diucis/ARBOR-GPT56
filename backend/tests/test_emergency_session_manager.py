import asyncio
from datetime import UTC, datetime

from models.sensor_event import SensorEvent
from schemas.agent import CaregiverConstraints
from schemas.assessment import ClinicalAssessment
from services.assessment_context_builder import AssessmentContextBuilder
from services.emergency_session_manager import EmergencySessionManager
from services.planner import Planner
from services.tool_executor import ToolExecutor


def _context(*, heart_rate: int = 132, temperature: float = 38.4, emg_score: float = 0.8):
    now = datetime.now(UTC)
    event = SensorEvent(
        id=1,
        timestamp=now,
        patient_id="patient-demo-001",
        heart_rate=heart_rate,
        temperature=temperature,
        motion=0.1,
        emg_score=emg_score,
        created_at=now,
    )
    return AssessmentContextBuilder().build(event, "emergency-pregnancy", "CLOUD", [])


def _assessment() -> ClinicalAssessment:
    return ClinicalAssessment(
        riskLevel="EMERGENCY",
        confidence=92,
        summary="The supplied emergency evidence needs urgent clinical review.",
        reasoningSteps=[
            "Current evidence reviewed.",
            "Patient context reviewed.",
            "Clinical guidance reviewed.",
        ],
        evidence=["Current Sensor Data", "Demo Patient Profile"],
        recommendation="Escalate for urgent clinician-led assessment.",
        recommendedActions=["find_doctor", "find_ambulance"],
    )


def _session():
    manager = EmergencySessionManager()
    planner = Planner()
    context = _context()
    assessment = _assessment()
    plan = planner.create_plan(assessment, context)
    session, created = manager.get_or_start("emergency-pregnancy", assessment, context, plan)
    assert created is True
    return manager, planner, session, context, assessment


def test_one_active_emergency_session_absorbs_continuous_sensor_evidence() -> None:
    manager, planner, session, _, assessment = _session()
    replacement = planner.create_plan(assessment, _context(heart_rate=140))

    returned, created = manager.get_or_start(
        "emergency-pregnancy", assessment, _context(heart_rate=140), replacement
    )

    assert created is False
    assert returned.id == session.id
    assert returned.plan.id == session.plan.id
    assert manager.current() is session


def test_reassessment_versions_the_existing_plan_and_preserves_constraints() -> None:
    manager, _, session, _, assessment = _session()
    session.plan.currentConstraints = CaregiverConstraints(maxFee=1000, ambulanceAllowed=True)
    changed_context = _context(heart_rate=145, temperature=39.0, emg_score=0.95)

    assert manager.should_reassess(changed_context) is True
    manager.apply_reassessment(assessment, changed_context)

    assert session.plan.plannerVersion == 2
    assert session.plan.executionVersion == 2
    assert session.plan.currentConstraints.maxFee == 1000
    assert session.plan.currentConstraints.ambulanceAllowed is True


def test_only_latest_execution_version_can_run_or_finish() -> None:
    manager, _, session, _, _ = _session()
    first_version = session.plan.executionVersion

    assert manager.begin_execution(session.plan, first_version) is True
    manager.advance_plan(session.plan, "Caregiver requested a different doctor.")

    assert manager.is_current_execution(session.plan, first_version) is False
    assert manager.begin_execution(session.plan, first_version) is False
    assert manager.begin_execution(session.plan, session.plan.executionVersion) is True
    manager.finish_execution(session.plan, first_version)
    assert session.active_execution_version == session.plan.executionVersion


def test_stale_executor_cannot_apply_a_tool_result() -> None:
    async def run() -> None:
        manager, planner, session, context, assessment = _session()
        stale_version = session.plan.executionVersion
        manager.advance_plan(session.plan, "Caregiver changed the doctor preference.")
        executor = ToolExecutor(planner=planner, session_manager=manager)

        session.plan.executionVersion = stale_version
        await executor.execute(session.plan, assessment, context)

        assert session.plan.tasks[0].status == "PENDING"

    asyncio.run(run())


def test_recovery_stays_with_same_session_and_does_not_start_another_plan() -> None:
    manager, planner, session, context, assessment = _session()
    manager.mark_recovery(True)
    alternate = planner.create_plan(assessment, context)
    returned, created = manager.get_or_start("emergency-pregnancy", assessment, context, alternate)

    assert created is False
    assert returned.id == session.id
    assert returned.status == "RECOVERING"
    manager.mark_recovery(False)
    assert manager.current() is session


def test_new_session_requires_previous_close_and_normal_monitoring() -> None:
    manager, planner, session, context, assessment = _session()
    manager.complete(session.plan)
    still_closed, created = manager.get_or_start(
        "emergency-pregnancy", assessment, context, planner.create_plan(assessment, context)
    )
    assert created is False
    assert still_closed.id == session.id

    manager.observe_normal_monitoring()
    new_context = _context(heart_rate=150)
    new_plan = planner.create_plan(assessment, new_context)
    new_session, created = manager.get_or_start(
        "emergency-pregnancy", assessment, new_context, new_plan
    )
    assert created is True
    assert new_session.id != session.id


def test_one_hundred_rapid_evidence_updates_keep_one_session_and_plan() -> None:
    manager, _, session, _, _ = _session()
    original_plan_id = session.plan.id

    for offset in range(100):
        manager.update_evidence(_context(heart_rate=133 + offset))

    assert manager.current() is session
    assert session.plan.id == original_plan_id
    assert session.plan.plannerVersion == 1
    assert session.plan.latestEvidenceTimestamp is not None


def test_multiple_replans_keep_the_same_execution_context() -> None:
    manager, _, session, _, _ = _session()
    session.plan.currentConstraints = CaregiverConstraints(
        maxFee=1000, preferredArea="Gulshan 1", ambulanceAllowed=True
    )

    manager.advance_plan(session.plan, "Caregiver updated doctor preferences.")
    manager.advance_plan(session.plan, "Doctor feedback was recorded.")
    manager.advance_plan(session.plan, "New sensor evidence updated the plan.")

    assert session.plan.plannerVersion == 4
    assert session.plan.executionVersion == 4
    assert session.plan.currentConstraints.maxFee == 1000
    assert session.plan.currentConstraints.preferredArea == "Gulshan 1"
    assert session.plan.currentConstraints.ambulanceAllowed is True


def test_session_metadata_is_attached_to_the_same_plan_for_judge_visibility() -> None:
    _, _, session, _, _ = _session()

    assert session.plan.sessionId == session.id
    assert session.plan.sessionStatus == "ACTIVE"
    assert session.plan.plannerVersion == 1
    assert session.plan.executionVersion == 1
    assert session.plan.latestEvidenceTimestamp is not None


def test_completed_session_cannot_begin_another_execution_version() -> None:
    manager, _, session, _, _ = _session()
    manager.complete(session.plan)

    assert manager.begin_execution(session.plan, session.plan.executionVersion) is False
    assert session.plan.sessionStatus == "COMPLETED"


def test_cancelled_session_requires_normal_monitoring_before_replacement() -> None:
    manager, planner, session, context, assessment = _session()
    manager.cancel(session.plan)

    replacement = planner.create_plan(assessment, context)
    returned, created = manager.get_or_start(
        "emergency-pregnancy", assessment, context, replacement
    )
    assert created is False
    assert returned.id == session.id

    manager.observe_normal_monitoring()
    replacement = planner.create_plan(assessment, context)
    returned, created = manager.get_or_start(
        "emergency-pregnancy", assessment, context, replacement
    )
    assert created is True
    assert returned.id != session.id
