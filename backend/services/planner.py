from uuid import uuid4

from schemas.agent import ActionName, CaregiverConstraints, ExecutionPlan, PlanTask
from schemas.assessment import AssessmentContext, ClinicalAssessment


class Planner:
    """Owns the OpenAI-provided execution plan and its execution state."""

    def __init__(self) -> None:
        self._runs: dict[str, tuple[ExecutionPlan, ClinicalAssessment, AssessmentContext]] = {}

    def create_plan(
        self, assessment: ClinicalAssessment, context: AssessmentContext
    ) -> ExecutionPlan:
        actions = list(dict.fromkeys(assessment.recommendedActions))
        plan = ExecutionPlan(
            id=str(uuid4()),
            goal="Coordinate the OpenAI-recommended maternal support actions.",
            tasks=[PlanTask(action=action) for action in actions],
            executionGraph=["OpenAI generated the execution plan."],
        )
        self._runs[plan.id] = (plan, assessment, context)
        return plan

    def create_preview(self, assessment: ClinicalAssessment) -> ExecutionPlan:
        """Returns a non-executable assessment preview for normal monitoring."""
        return ExecutionPlan(
            id="monitoring-preview",
            goal="Continue normal monitoring.",
            tasks=[
                PlanTask(action=action) for action in dict.fromkeys(assessment.recommendedActions)
            ],
            executionGraph=["Assessment preview generated; no emergency session started."],
        )

    def get_run(
        self, plan_id: str
    ) -> tuple[ExecutionPlan, ClinicalAssessment, AssessmentContext] | None:
        return self._runs.get(plan_id)

    def next_task(self, plan: ExecutionPlan) -> PlanTask | None:
        return next((task for task in plan.tasks if task.status == "PENDING"), None)

    def record_failure(self, plan: ExecutionPlan, task: PlanTask, result: str) -> None:
        task.status = "FAILED"
        task.result = result
        plan.alternativeStrategy = (
            "The planner will continue with the next OpenAI-recommended action."
        )
        plan.executionGraph.append(f"{task.action} failed: {result}")

    def apply_constraints(self, plan: ExecutionPlan, constraints: CaregiverConstraints) -> bool:
        updates = constraints.model_dump(exclude_none=True)
        if not updates:
            return False
        merged = plan.currentConstraints.model_copy(update=updates)
        plan.currentConstraints = merged
        plan.executionGraph.append("Caregiver constraints added to the plan.")
        if any(
            key in updates
            for key in {
                "maxFee",
                "preferredHospital",
                "avoidHospital",
                "doctorGender",
                "preferredArea",
            }
        ):
            doctor_task = next((task for task in plan.tasks if task.action == "find_doctor"), None)
            if doctor_task is not None:
                doctor_task.status = "PENDING"
                doctor_task.result = "Constraints updated; searching for another doctor."
                plan.alternativeStrategy = "Doctor search is rerunning with caregiver constraints."
                plan.executionGraph.append(
                    "Searching again for a doctor using updated constraints."
                )
        if constraints.ambulanceAllowed is False:
            ambulance_task = next(
                (task for task in plan.tasks if task.action == "find_ambulance"), None
            )
            if ambulance_task is not None and ambulance_task.status == "PENDING":
                ambulance_task.status = "COMPLETED"
                ambulance_task.result = "Ambulance deferred by caregiver."
                plan.executionGraph.append("Ambulance assignment deferred by caregiver.")
        return True

    def queue_requested_action(self, plan: ExecutionPlan, action: ActionName) -> None:
        task = next((item for item in plan.tasks if item.action == action), None)
        if task is None:
            plan.tasks.append(PlanTask(action=action))
        else:
            task.status = "PENDING"
            task.result = "Requested by caregiver; awaiting execution."
        plan.alternativeStrategy = f"Caregiver requested {action}; the plan was updated."
        plan.executionGraph.append(f"Planner added caregiver request: {action}.")

    def apply_doctor_response(self, plan: ExecutionPlan, response: str) -> None:
        if response == "ACCEPT_CASE":
            plan.doctorReviewStatus = "ACCEPTED"
            plan.executionGraph.append("Doctor Review: Accepted.")
            return
        if response == "REJECT_CASE":
            plan.doctorReviewStatus = "REJECTED"
            if plan.selectedDoctor:
                plan.rejectedDoctors.append(plan.selectedDoctor)
            doctor_task = next((task for task in plan.tasks if task.action == "find_doctor"), None)
            report_task = next(
                (task for task in plan.tasks if task.action == "generate_report"), None
            )
            if doctor_task is not None:
                doctor_task.status = "PENDING"
                doctor_task.result = "Doctor rejected the case; searching another doctor."
            if report_task is not None:
                report_task.status = "PENDING"
                report_task.result = "Refreshing the report for the next doctor review."
            plan.alternativeStrategy = (
                "Searching another suitable doctor after the doctor rejected the case."
            )
            plan.executionGraph.append("Doctor Review: Rejected. Searching another doctor.")
            return
        plan.doctorReviewStatus = "NEEDS_INFORMATION"
        plan.executionGraph.append("Doctor Review: More information requested from caregiver.")

    def record_doctor_feedback(self, plan: ExecutionPlan) -> None:
        plan.executionGraph.append("Planner recorded doctor feedback for caregiver follow-up.")

    def update_assessment(
        self, plan: ExecutionPlan, assessment: ClinicalAssessment, context: AssessmentContext
    ) -> None:
        self._runs[plan.id] = (plan, assessment, context)
        report_task = next((task for task in plan.tasks if task.action == "generate_report"), None)
        if report_task is not None:
            report_task.status = "PENDING"
            report_task.result = "Assessment updated with caregiver information."
        plan.doctorReviewStatus = "UPDATED"
        plan.executionGraph.append("Assessment updated with caregiver-provided information.")

    def refresh_run(
        self, plan: ExecutionPlan, assessment: ClinicalAssessment, context: AssessmentContext
    ) -> None:
        self._runs[plan.id] = (plan, assessment, context)


planner = Planner()


def get_planner() -> Planner:
    return planner
