import asyncio
from datetime import UTC, datetime

from models.sensor_event import SensorEvent
from schemas.agent import ExecutionPlan, PlanTask
from schemas.assessment import ClinicalAssessment
from services.assessment_context_builder import AssessmentContextBuilder
from services.caregiver_chat_tool import CaregiverChatTool
from services.offline_continuity_manager import OfflineContinuityManager
from services.planner import Planner
from services.tool_executor import ToolExecutor


def test_offline_timeline_is_ordered_and_synchronizes_without_loss() -> None:
    async def run() -> None:
        manager = OfflineContinuityManager(CaregiverChatTool())
        plan = ExecutionPlan(id="offline-plan", goal="Protect patient", tasks=[])
        plan.status = "RUNNING"
        await manager.register_plan(plan, "EMERGENCY")
        await manager.set_simulated_loss(True)
        await manager.cache_sensor_event(
            SensorEvent(
                id=99,
                timestamp=datetime.now(UTC),
                patient_id="patient-demo-001",
                heart_rate=125,
                temperature=38.1,
                motion=0.1,
                emg_score=0.8,
                created_at=datetime.now(UTC),
            )
        )
        recovery = await manager.set_simulated_loss(False)
        timeline = recovery["timeline"]
        assert plan.status == "RUNNING"
        assert recovery["eventsLost"] == 0
        assert recovery["networkState"] == "RECOVERING"
        assert recovery["highestHeartRate"] == 125
        assert recovery["highestTemperature"] == 38.1
        assert recovery["highestEmg"] == 0.8
        assert recovery["recoveryAnalysis"]["observations"]
        assert "Offline continuity preserved" in recovery["recoveryAnalysis"]["conclusion"]
        assert recovery["localActions"] == [
            "Alarm activated",
            "Voice guidance",
            "Sensor monitoring",
        ]
        assert [item["timestamp"] for item in timeline] == sorted(
            item["timestamp"] for item in timeline
        )
        assert any(item["summary"] == "Alarm activated" for item in timeline)
        assert any(item["summary"] == "Synchronization complete" for item in timeline)

    asyncio.run(run())


def test_executor_pauses_offline_then_resumes_once() -> None:
    async def run() -> None:
        now = datetime.now(UTC)
        event = SensorEvent(
            id=100,
            timestamp=now,
            patient_id="patient-demo-001",
            heart_rate=120,
            temperature=38.0,
            motion=0.1,
            emg_score=0.8,
            created_at=now,
        )
        context = AssessmentContextBuilder().build(event, "emergency-pregnancy", "CLOUD", [])
        assessment = ClinicalAssessment(
            riskLevel="EMERGENCY",
            confidence=90,
            summary="Emergency demo context.",
            reasoningSteps=["Sensors reviewed.", "Profile reviewed.", "Guidance reviewed."],
            evidence=["Current Sensor Data", "Demo Patient Profile"],
            recommendation="Urgent clinician review.",
            recommendedActions=["find_ambulance"],
        )
        manager = OfflineContinuityManager(CaregiverChatTool())
        await manager.set_simulated_loss(True)
        plan = ExecutionPlan(
            id="offline-executor", goal="Protect patient", tasks=[PlanTask(action="find_ambulance")]
        )
        execution = asyncio.create_task(
            ToolExecutor(
                planner=Planner(), caregiver_chat=CaregiverChatTool(), offline_manager=manager
            ).execute(plan, assessment, context)
        )
        await asyncio.sleep(0)
        assert plan.status == "OFFLINE"
        assert plan.tasks[0].status == "PENDING"
        await manager.set_simulated_loss(False)
        await execution
        assert plan.status == "COMPLETED"
        assert plan.tasks[0].status == "COMPLETED"
        assert plan.executionGraph.count("find_ambulance started.") == 1

    asyncio.run(run())
