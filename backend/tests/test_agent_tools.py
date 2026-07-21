import asyncio
from datetime import UTC, datetime
from pathlib import Path

from models.sensor_event import SensorEvent
from schemas.agent import (
    CaregiverConstraints,
    CaregiverMessageUnderstanding,
    ExecutionPlan,
    PlanTask,
)
from schemas.assessment import ClinicalAssessment
from services.ambulance_registry_tool import AmbulanceRegistryTool
from services.assessment_context_builder import AssessmentContextBuilder
from services.caregiver_chat_tool import CaregiverChatTool
from services.doctor_registry_tool import DoctorRegistryTool
from services.emergency_session_manager import EmergencySessionManager
from services.planner import Planner
from services.report_generator_tool import ReportGeneratorTool
from services.tool_executor import ToolExecutor


class StubConstraintExtractor:
    def __init__(self, constraints: CaregiverConstraints) -> None:
        self._constraints = constraints

    def understand(self, _: str) -> CaregiverMessageUnderstanding:
        return CaregiverMessageUnderstanding(constraints=self._constraints)


class StubMessageUnderstandingExtractor(StubConstraintExtractor):
    def __init__(self, understanding: CaregiverMessageUnderstanding) -> None:
        super().__init__(understanding.constraints)
        self._understanding = understanding

    def understand(self, _: str) -> CaregiverMessageUnderstanding:
        return self._understanding

    def summarize_doctor_feedback(self, message: str) -> str:
        return f"Doctor requested: {message}"


class RecordingChat(CaregiverChatTool):
    def __init__(self) -> None:
        super().__init__()
        self.events: list[tuple[str, dict[str, object]]] = []

    async def broadcast(self, event_type: str, payload: dict[str, object]) -> None:
        self.events.append((event_type, payload))


def context_and_assessment():
    now = datetime.now(UTC)
    event = SensorEvent(
        id=91,
        timestamp=now,
        patient_id="patient-demo-001",
        heart_rate=125,
        temperature=38.1,
        motion=0.1,
        emg_score=0.8,
        created_at=now,
    )
    context = AssessmentContextBuilder().build(event, "emergency-pregnancy", "CLOUD", [])
    assessment = ClinicalAssessment(
        riskLevel="EMERGENCY",
        confidence=91,
        summary="Supplied context needs urgent clinician review.",
        reasoningSteps=["Sensor values reviewed.", "Profile reviewed.", "Guidance reviewed."],
        evidence=["Current Sensor Data", "Demo Patient Profile"],
        recommendation="Seek urgent clinician-led assessment.",
        recommendedActions=["find_doctor", "notify_husband", "generate_report", "find_ambulance"],
    )
    return context, assessment


def test_doctor_tool_selects_available_alternative() -> None:
    result = DoctorRegistryTool().execute()
    assert result.success is True
    assert result.data["doctorName"] == "Dr Probha"
    assert result.data["unavailableDoctor"] == "Dr Masud"


def test_doctor_tool_uses_caregiver_constraints() -> None:
    result = DoctorRegistryTool().execute(
        constraints=CaregiverConstraints(maxFee=800, doctorGender="Female")
    )
    assert result.success is True
    assert result.data["doctorName"] == "Dr Akter"


def test_ambulance_tool_selects_nearest_available() -> None:
    result = AmbulanceRegistryTool().execute()
    assert result.success is True
    assert result.data["id"] == "AMB-204"


def test_planner_uses_openai_recommended_actions() -> None:
    context, assessment = context_and_assessment()
    plan = Planner().create_plan(assessment, context)
    assert [task.action for task in plan.tasks] == assessment.recommendedActions


def test_report_generator_creates_local_report() -> None:
    context, assessment = context_and_assessment()
    result = ReportGeneratorTool().execute(assessment, context, "test-agent-report")
    report_path = Path(str(result.data["reportPath"]))
    assert result.success is True
    assert report_path.exists()
    report_path.unlink()


def test_execution_pauses_for_approval_then_resumes() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        planner = Planner()
        chat = CaregiverChatTool()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubConstraintExtractor(CaregiverConstraints(approval=True)),
        )
        plan = ExecutionPlan(
            id="approval-test",
            goal="Test approval",
            tasks=[PlanTask(action="notify_husband"), PlanTask(action="generate_report")],
        )
        execution = asyncio.create_task(executor.execute(plan, assessment, context))
        for _ in range(20):
            if plan.status == "WAITING_APPROVAL":
                break
            await asyncio.sleep(0)
        assert plan.status == "WAITING_APPROVAL"
        assert await chat.respond(plan.id, "Approve") is True
        for _ in range(20):
            if plan.doctorReviewStatus == "WAITING":
                break
            await asyncio.sleep(0)
        assert await chat.respond_doctor_review(plan.id, "ACCEPT_CASE") is True
        await execution
        assert plan.status == "COMPLETED"
        assert all(task.status == "COMPLETED" for task in plan.tasks)
        report = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "reports"
            / f"assessment-{plan.id}.html"
        )
        if report.exists():
            report.unlink()

    asyncio.run(run())


def test_doctor_rejection_selects_another_doctor() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        planner = Planner()
        chat = CaregiverChatTool()
        executor = ToolExecutor(planner=planner, caregiver_chat=chat)
        plan = ExecutionPlan(
            id="doctor-reject-test",
            goal="Test doctor rejection",
            tasks=[PlanTask(action="find_doctor"), PlanTask(action="generate_report")],
        )
        execution = asyncio.create_task(executor.execute(plan, assessment, context))
        for _ in range(20):
            if plan.doctorReviewStatus == "WAITING":
                break
            await asyncio.sleep(0)
        assert plan.selectedDoctor == "Dr Probha"
        assert await chat.respond_doctor_review(plan.id, "REJECT_CASE") is True
        for _ in range(20):
            if plan.doctorReviewStatus == "WAITING" and plan.selectedDoctor == "Dr Rahman":
                break
            await asyncio.sleep(0)
        assert plan.selectedDoctor == "Dr Rahman"
        assert await chat.respond_doctor_review(plan.id, "ACCEPT_CASE") is True
        await execution
        assert plan.status == "COMPLETED"
        assert "Dr Probha" in plan.rejectedDoctors
        report = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "reports"
            / f"assessment-{plan.id}.html"
        )
        if report.exists():
            report.unlink()

    asyncio.run(run())


def test_doctor_information_request_pauses_then_resumes() -> None:
    class StubAssessmentService:
        def assess(self, context):
            return assessment

    async def run() -> None:
        nonlocal assessment
        context, assessment = context_and_assessment()
        planner = Planner()
        chat = CaregiverChatTool()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            assessment_service=StubAssessmentService(),
        )
        plan = ExecutionPlan(
            id="doctor-info-test",
            goal="Test doctor information",
            tasks=[PlanTask(action="generate_report")],
        )
        execution = asyncio.create_task(executor.execute(plan, assessment, context))
        for _ in range(20):
            if plan.doctorReviewStatus == "WAITING":
                break
            await asyncio.sleep(0)
        assert await chat.respond_doctor_review(plan.id, "NEED_MORE_INFORMATION") is True
        for _ in range(20):
            if plan.currentTask == "caregiver_information":
                break
            await asyncio.sleep(0)
        assert await chat.respond(plan.id, "Blood pressure was checked this morning.") is True
        await execution
        assert plan.status == "COMPLETED"
        assert plan.doctorReviewStatus == "UPDATED"
        assert "Assessment updated" in " ".join(plan.executionGraph)
        report = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "reports"
            / f"assessment-{plan.id}.html"
        )
        if report.exists():
            report.unlink()

    assessment = None
    asyncio.run(run())


def test_constraints_update_plan_and_rerun_doctor_search() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        planner = Planner()
        chat = CaregiverChatTool()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubConstraintExtractor(
                CaregiverConstraints(approval=True, maxFee=800, doctorGender="Female")
            ),
        )
        plan = ExecutionPlan(
            id="constraint-test",
            goal="Test constraints",
            tasks=[PlanTask(action="find_doctor"), PlanTask(action="notify_husband")],
        )
        execution = asyncio.create_task(executor.execute(plan, assessment, context))
        for _ in range(20):
            if plan.status == "WAITING_APPROVAL":
                break
            await asyncio.sleep(0)
        assert await chat.respond(plan.id, "Female doctor under 800 please") is True
        await execution
        doctor_task = plan.tasks[0]
        assert doctor_task.status == "COMPLETED"
        assert "Dr Akter" in (doctor_task.result or "")
        assert plan.currentConstraints.maxFee == 800
        assert "Searching again" in " ".join(plan.executionGraph)

    asyncio.run(run())


def test_caregiver_request_replans_and_confirms_ambulance_assignment() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": ["find_ambulance"]})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(
                CaregiverMessageUnderstanding(
                    requestedActions=["find_ambulance"],
                    acknowledgement="Understood. Searching the ambulance registry now.",
                )
            ),
        )

        await executor.handle_caregiver_message(plan.id, "Book an ambulance")
        for _ in range(30):
            if plan.status == "COMPLETED" and plan.tasks[0].status == "COMPLETED":
                break
            await asyncio.sleep(0)

        assert plan.status == "COMPLETED"
        assert "Ambulance AMB-204 has been assigned" in (plan.tasks[0].result or "")
        assert any(event_type == "agent_understanding" for event_type, _ in chat.events)
        assert any(
            event_type == "tool_updated" and payload["success"] is True
            for event_type, payload in chat.events
        )

    asyncio.run(run())


def test_combined_doctor_and_ambulance_request_uses_one_execution_context() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(
                CaregiverMessageUnderstanding(
                    constraints=CaregiverConstraints(maxFee=1000, preferredArea="Gulshan 1"),
                    requestedActions=["find_doctor", "find_ambulance"],
                    acknowledgement="Understood. Updating the doctor search and ambulance request.",
                )
            ),
        )

        message = "Find another doctor near Gulshan 1 under 1000 BDT and book an ambulance."
        assert await chat.respond(plan.id, message) is False
        await executor.handle_caregiver_message(plan.id, message)
        for _ in range(30):
            if plan.status == "COMPLETED":
                break
            await asyncio.sleep(0)

        results = {task.action: task.result for task in plan.tasks}
        assert "BDT 550" in (results["find_doctor"] or "")
        assert "geographic coordinates" in (results["find_doctor"] or "")
        assert "Ambulance AMB-204 has been assigned" in (results["find_ambulance"] or "")
        assert any(
            event_type == "agent_understanding"
            and payload["requestedActions"] == ["find_doctor", "find_ambulance"]
            for event_type, payload in chat.events
        )
        event_types = [event_type for event_type, _ in chat.events]
        assert event_types.index("caregiver_message") < event_types.index("agent_understanding")
        assert event_types.index("agent_understanding") < event_types.index("plan_updated")
        assert event_types.index("plan_updated") < event_types.index("tool_updated")

    asyncio.run(run())


def test_repeated_caregiver_request_preserves_constraints_and_reexecutes_actions() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(
                CaregiverMessageUnderstanding(
                    constraints=CaregiverConstraints(maxFee=1000, preferredArea="Gulshan 1"),
                    requestedActions=["find_doctor", "find_ambulance"],
                    acknowledgement="Understood. Replanning doctor and ambulance actions.",
                )
            ),
        )

        for attempt in range(3):
            await executor.handle_caregiver_message(
                plan.id, "Find another doctor near Gulshan 1 under 1000 BDT and book an ambulance."
            )
            for _ in range(30):
                if plan.status in {"COMPLETED", "WAITING_APPROVAL"}:
                    break
                await asyncio.sleep(0)
            results = {task.action: task.result for task in plan.tasks}
            if attempt < 2:
                assert any(fee in (results["find_doctor"] or "") for fee in ("BDT 550", "BDT 750"))
                assert "Ambulance AMB-204 has been assigned" in (results["find_ambulance"] or "")
            else:
                assert plan.status == "WAITING_APPROVAL"
                assert "No available doctor satisfies" in (results["find_doctor"] or "")

        assert sum(event_type == "tool_updated" for event_type, _ in chat.events) == 5

    asyncio.run(run())


def test_impossible_doctor_request_stays_visible_and_waits_for_a_human() -> None:
    class ImpossibleRequestExtractor(StubMessageUnderstandingExtractor):
        def understand(self, message: str) -> CaregiverMessageUnderstanding:
            if message == "Reject":
                return CaregiverMessageUnderstanding(
                    constraints=CaregiverConstraints(approval=False),
                    acknowledgement="Understood. The requested doctor search has been declined.",
                )
            return super().understand(message)

    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=ImpossibleRequestExtractor(
                CaregiverMessageUnderstanding(
                    constraints=CaregiverConstraints(maxFee=200),
                    requestedActions=["find_doctor"],
                    acknowledgement="Understood. Searching for a doctor under 200 BDT.",
                )
            ),
        )

        await executor.handle_caregiver_message(plan.id, "Find a doctor under 200 BDT")
        for _ in range(30):
            if plan.status == "WAITING_APPROVAL":
                break
            await asyncio.sleep(0)

        assert plan.status == "WAITING_APPROVAL"
        assert any(
            event_type == "tool_updated" and payload["success"] is False
            for event_type, payload in chat.events
        )
        assert "No available doctor satisfies all requested constraints." in (
            plan.tasks[0].result or ""
        )
        assert await chat.respond(plan.id, "Reject") is True
        for _ in range(30):
            if plan.status in {"COMPLETED", "DECLINED"}:
                break
            await asyncio.sleep(0)

    asyncio.run(run())


def test_doctor_feedback_is_interpreted_and_sent_to_the_caregiver() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        planner = Planner()
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(
                CaregiverMessageUnderstanding(acknowledgement="Doctor feedback understood.")
            ),
        )
        plan = ExecutionPlan(
            id="doctor-feedback-test",
            goal="Test doctor feedback",
            tasks=[PlanTask(action="generate_report")],
        )
        execution = asyncio.create_task(executor.execute(plan, assessment, context))
        for _ in range(30):
            if plan.doctorReviewStatus == "WAITING":
                break
            await asyncio.sleep(0)

        assert await chat.respond_doctor_review(
            plan.id, "ACCEPT_CASE", "Bring previous prescriptions."
        )
        await execution

        assert "GPT-5.6 understood the doctor feedback." in plan.executionGraph
        assert any(
            event_type == "conversation_message"
            and "Doctor requested: Bring previous prescriptions." in str(payload["message"])
            for event_type, payload in chat.events
        )
        report = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "reports"
            / f"assessment-{plan.id}.html"
        )
        if report.exists():
            report.unlink()

    asyncio.run(run())


def test_caregiver_question_about_selected_doctor_uses_current_plan_without_a_tool() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.selectedDoctor = "Dr Akter"
        plan.tasks[0].status = "COMPLETED"
        plan.tasks[0].result = "Dr Akter is available. Consultation fee: BDT 750."
        plan.status = "WAITING_APPROVAL"
        chat = RecordingChat()
        executor = ToolExecutor(planner=planner, caregiver_chat=chat)

        await executor.handle_caregiver_message(plan.id, "Which doctor did you choose?")

        assert plan.selectedDoctor == "Dr Akter"
        assert plan.tasks[0].status == "COMPLETED"
        assert not any(event_type == "tool_updated" for event_type, _ in chat.events)
        assert any(
            event_type == "conversation_message"
            and "Dr Akter is the currently selected doctor" in str(payload["message"])
            for event_type, payload in chat.events
        )

    asyncio.run(run())


def test_caregiver_reports_unavailable_doctor_replans_and_executes_doctor_tool() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(CaregiverMessageUnderstanding()),
        )

        await executor.handle_caregiver_message(plan.id, "Dr. Masud is unavailable.")
        for _ in range(30):
            if plan.status == "COMPLETED":
                break
            await asyncio.sleep(0)

        assert "Dr Masud" in plan.rejectedDoctors
        assert plan.tasks[0].action == "find_doctor"
        assert plan.tasks[0].status == "COMPLETED"
        assert any(event_type == "tool_updated" for event_type, _ in chat.events)

    asyncio.run(run())


def test_caregiver_fee_objection_creates_budget_constraint_and_replans() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.selectedDoctor = "Dr Probha"
        plan.tasks = [
            PlanTask(
                action="find_doctor",
                status="COMPLETED",
                result="Dr Probha is available. Consultation fee: BDT 1500.",
            )
        ]
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(CaregiverMessageUnderstanding()),
        )

        await executor.handle_caregiver_message(plan.id, "The consultation fee is too high.")
        for _ in range(30):
            if plan.status == "COMPLETED" and plan.selectedDoctor == "Dr Rahman":
                break
            await asyncio.sleep(0)

        assert plan.currentConstraints.maxFee == 1499
        assert plan.selectedDoctor == "Dr Rahman"
        assert "BDT 550" in (plan.tasks[0].result or "")

    asyncio.run(run())


def test_explicit_gender_and_budget_request_replans_when_gpt_extraction_falls_back() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.status = "DECLINED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(
                CaregiverMessageUnderstanding(
                    acknowledgement=(
                        "I could not identify an actionable request. "
                        "Please clarify your preference."
                    )
                )
            ),
        )

        await executor.handle_caregiver_message(plan.id, "Find a female doctor under 1000 BDT.")
        for _ in range(30):
            if plan.status == "COMPLETED":
                break
            await asyncio.sleep(0)

        assert plan.currentConstraints.doctorGender == "Female"
        assert plan.currentConstraints.maxFee == 1000
        assert plan.selectedDoctor == "Dr Akter"
        assert any(event_type == "tool_updated" for event_type, _ in chat.events)

    asyncio.run(run())


def test_caregiver_request_for_another_doctor_replans_the_same_plan() -> None:
    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(update={"recommendedActions": []})
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        plan.selectedDoctor = "Dr Probha"
        plan.status = "COMPLETED"
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(CaregiverMessageUnderstanding()),
        )

        await executor.handle_caregiver_message(plan.id, "Find another doctor.")
        for _ in range(30):
            if plan.status == "COMPLETED" and plan.selectedDoctor == "Dr Rahman":
                break
            await asyncio.sleep(0)

        assert "Dr Probha" in plan.rejectedDoctors
        assert plan.selectedDoctor == "Dr Rahman"
        assert "Replanning" in " ".join(plan.executionGraph)

    asyncio.run(run())


def test_caregiver_messages_adapt_one_active_emergency_session_end_to_end() -> None:
    async def wait_for(plan, status: str, version: int) -> None:
        for _ in range(60):
            if plan.status == status and plan.plannerVersion == version:
                return
            await asyncio.sleep(0)
        raise AssertionError(f"Plan did not reach {status} at version {version}.")

    async def run() -> None:
        context, assessment = context_and_assessment()
        assessment = assessment.model_copy(
            update={"recommendedActions": ["find_doctor", "notify_husband"]}
        )
        planner = Planner()
        plan = planner.create_plan(assessment, context)
        session_manager = EmergencySessionManager()
        session, created = session_manager.get_or_start(
            "emergency-pregnancy", assessment, context, plan
        )
        assert created is True
        chat = RecordingChat()
        executor = ToolExecutor(
            planner=planner,
            caregiver_chat=chat,
            constraint_extractor=StubMessageUnderstandingExtractor(CaregiverMessageUnderstanding()),
            session_manager=session_manager,
        )

        execution = asyncio.create_task(executor.execute(plan, assessment, context))
        await wait_for(plan, "WAITING_APPROVAL", 1)
        assert plan.selectedDoctor == "Dr Probha"
        assert any(
            event_type == "approval_requested"
            and "Dr Probha is available" in str(payload["message"])
            and "BDT 1500" in str(payload["message"])
            and "Next availability: Now" in str(payload["message"])
            for event_type, payload in chat.events
        )

        await executor.handle_caregiver_message(plan.id, "Which doctor did you choose?")
        assert plan.plannerVersion == 1
        assert plan.status == "WAITING_APPROVAL"
        assert any(
            "currently selected doctor" in str(payload["message"])
            for event_type, payload in chat.events
            if event_type == "conversation_message"
        )

        await executor.handle_caregiver_message(plan.id, "Dr. Masud is unavailable.")
        await wait_for(plan, "WAITING_APPROVAL", 2)
        assert "Dr Masud" in plan.rejectedDoctors

        await executor.handle_caregiver_message(plan.id, "The consultation fee is too high.")
        await wait_for(plan, "WAITING_APPROVAL", 3)
        assert plan.currentConstraints.maxFee == 1499
        assert plan.selectedDoctor == "Dr Rahman"

        await executor.handle_caregiver_message(plan.id, "Find another doctor.")
        await wait_for(plan, "WAITING_APPROVAL", 4)
        assert plan.selectedDoctor == "Dr Akter"
        assert session_manager.current() is session

        assert await chat.respond(plan.id, "Approve") is True
        for _ in range(60):
            if plan.status == "COMPLETED":
                break
            await asyncio.sleep(0)
        await execution
        assert plan.status == "COMPLETED"
        assert session_manager.current() is session
        assert session.id == plan.sessionId

    asyncio.run(run())
