from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from core.dependencies import get_database_session
from repositories.sensor_events import SensorEventRepository
from schemas.assessment import ClinicalAssessmentResponse, DemoScenario
from services.assessment_context_builder import AssessmentContextBuilder
from services.assessment_service import AssessmentResponseError, get_assessment_service
from services.cloud_decision_manager import get_cloud_decision_manager
from services.emergency_session_manager import get_emergency_session_manager
from services.planner import get_planner
from services.sensor_simulator import get_sensor_simulator

router = APIRouter(tags=["assessment"])
repository = SensorEventRepository()
context_builder = AssessmentContextBuilder()


@router.get("/clinical-assessment", response_model=ClinicalAssessmentResponse)
def clinical_assessment(
    scenario: DemoScenario = Query(...),
    simulate_failure: bool = False,
    session: Session = Depends(get_database_session),
) -> ClinicalAssessmentResponse:
    get_sensor_simulator().set_scenario(scenario)
    event = repository.latest(session)
    if event is None:
        raise HTTPException(status_code=404, detail="No sensor events are available.")

    recent_events = [item for item in repository.history(session, limit=6) if item.id != event.id][
        :5
    ]
    cloud_status = get_cloud_decision_manager().decide(event, simulate_api_failure=simulate_failure)
    context = context_builder.build(event, scenario, cloud_status.mode, recent_events)
    session_manager = get_emergency_session_manager()
    planner = get_planner()
    current = session_manager.current()

    if scenario != "emergency-pregnancy":
        session_manager.observe_normal_monitoring()
        if cloud_status.mode != "CLOUD":
            raise HTTPException(status_code=503, detail="Cloud assessment is unavailable.")
        try:
            assessment = get_assessment_service().assess(context)
        except AssessmentResponseError as error:
            raise HTTPException(
                status_code=502, detail="Cloud assessment response is unavailable."
            ) from error
        plan = planner.create_preview(assessment)
    elif current and current.status in {"ACTIVE", "RECOVERING"}:
        if cloud_status.mode == "CLOUD" and session_manager.should_reassess(context):
            try:
                assessment = get_assessment_service().assess(context)
                planner.refresh_run(current.plan, assessment, context)
                current = session_manager.apply_reassessment(assessment, context)
            except AssessmentResponseError:
                session_manager.update_evidence(context)
                planner.refresh_run(current.plan, current.assessment, current.context)
        else:
            session_manager.update_evidence(context)
            planner.refresh_run(current.plan, current.assessment, current.context)
        assessment = current.assessment
        context = current.context
        plan = current.plan
    else:
        if current and current.status in {"COMPLETED", "CANCELLED"}:
            # An explicit Emergency selection is the deliberate boundary between
            # completed demo sessions; normal monitoring never starts a session.
            session_manager.observe_normal_monitoring()
        if cloud_status.mode != "CLOUD":
            raise HTTPException(status_code=503, detail="Cloud assessment is unavailable.")
        try:
            assessment = get_assessment_service().assess(context)
        except AssessmentResponseError as error:
            raise HTTPException(
                status_code=502, detail="Cloud assessment response is unavailable."
            ) from error
        plan = planner.create_plan(assessment, context)
        current, _ = session_manager.get_or_start(scenario, assessment, context, plan)
        assessment = current.assessment
        context = current.context
        plan = current.plan
    return ClinicalAssessmentResponse(
        assessment=assessment,
        inputContext=context,
        generatedAt=datetime.now(UTC),
        plan=plan,
    )
