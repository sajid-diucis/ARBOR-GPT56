import asyncio
import re

from schemas.agent import CaregiverMessageUnderstanding, ExecutionPlan, PlanTask, ToolResult
from schemas.assessment import AssessmentContext, ClinicalAssessment
from services.assessment_service import (
    AssessmentResponseError,
    AssessmentService,
    get_assessment_service,
)
from services.caregiver_chat_tool import CaregiverChatTool, get_caregiver_chat_tool
from services.caregiver_constraint_extractor import (
    CaregiverConstraintExtractor,
    get_caregiver_constraint_extractor,
)
from services.emergency_session_manager import (
    EmergencySessionManager,
    get_emergency_session_manager,
)
from services.offline_continuity_manager import (
    OfflineContinuityManager,
    get_offline_continuity_manager,
)
from services.planner import Planner, get_planner
from services.tool_registry import ToolRegistry, get_tool_registry


class ToolExecutor:
    """Executes the OpenAI plan in order and sends results back to the planner."""

    def __init__(
        self,
        planner: Planner | None = None,
        registry: ToolRegistry | None = None,
        caregiver_chat: CaregiverChatTool | None = None,
        constraint_extractor: CaregiverConstraintExtractor | None = None,
        assessment_service: AssessmentService | None = None,
        offline_manager: OfflineContinuityManager | None = None,
        session_manager: EmergencySessionManager | None = None,
    ) -> None:
        self._planner = planner or get_planner()
        self._registry = registry or get_tool_registry()
        self._caregiver_chat = caregiver_chat or get_caregiver_chat_tool()
        self._constraint_extractor = constraint_extractor or get_caregiver_constraint_extractor()
        self._assessment_service = assessment_service or get_assessment_service()
        self._offline_manager = offline_manager or get_offline_continuity_manager()
        self._session_manager = session_manager or get_emergency_session_manager()

    async def execute(
        self, plan: ExecutionPlan, assessment: ClinicalAssessment, context: AssessmentContext
    ) -> None:
        execution_version = plan.executionVersion
        session_managed = plan.sessionId is not None
        if session_managed and not self._session_manager.begin_execution(plan, execution_version):
            return
        plan.status = "RUNNING"
        try:
            await self._offline_manager.register_plan(plan, assessment.riskLevel)
            await self._publish_plan(plan)
            current_assessment = assessment
            current_context = context
            while task := self._planner.next_task(plan):
                if session_managed and not self._session_manager.is_current_execution(
                    plan, execution_version
                ):
                    return
                await self._offline_manager.wait_until_online(plan)
                current_assessment, current_context = await self._execute_task(
                    plan, task, current_assessment, current_context
                )
                if session_managed and not self._session_manager.is_current_execution(
                    plan, execution_version
                ):
                    return
                if plan.status == "DECLINED":
                    return
            if session_managed and not self._session_manager.is_current_execution(
                plan, execution_version
            ):
                return
            plan.currentTask = None
            plan.status = "COMPLETED"
            if session_managed:
                self._session_manager.complete(plan)
            await self._publish_plan(plan)
        finally:
            if session_managed:
                self._session_manager.finish_execution(plan, execution_version)

    async def handle_caregiver_message(self, plan_id: str, message: str) -> None:
        run = self._planner.get_run(plan_id)
        if run is None:
            await self._caregiver_chat.broadcast(
                "conversation_message",
                {
                    "planId": plan_id,
                    "sender": "AI",
                    "message": "There is no active care plan available for this request.",
                },
            )
            return

        plan, assessment, context = run
        changed = await self._apply_caregiver_message(plan, message)
        if changed:
            self._advance_session(plan, "Caregiver message updated the execution context.")
            await self._publish_plan(plan)
        if plan.status in {"COMPLETED", "DECLINED", "WAITING_APPROVAL"} and changed:
            if plan.status == "WAITING_APPROVAL":
                self._caregiver_chat.dismiss_approval_for_replan(plan.id)
                for task in plan.tasks:
                    if task.status == "WAITING_APPROVAL":
                        task.status = "PENDING"
                        task.result = "Approval request refreshed after caregiver plan update."
            plan.status = "PENDING"
            await self._publish_plan(plan)
            asyncio.create_task(self.execute(plan, assessment, context))
        elif changed and plan.status == "RUNNING":
            asyncio.create_task(self.execute(plan, assessment, context))

    async def _apply_caregiver_message(self, plan: ExecutionPlan, message: str) -> bool:
        """Runs the only caregiver conversation-to-execution planning path."""
        state_answer = self._answer_from_current_execution(plan, message)
        if state_answer is not None:
            await self._caregiver_chat.broadcast(
                "agent_understanding",
                {
                    "planId": plan.id,
                    "message": "Answered from the current emergency execution state.",
                    "requestedActions": [],
                    "constraints": {},
                },
            )
            await self._caregiver_chat.broadcast(
                "conversation_message", {"planId": plan.id, "sender": "AI", "message": state_answer}
            )
            plan.executionGraph.append(
                "Caregiver question answered from the current execution state."
            )
            await self._publish_plan(plan)
            return False

        understanding = self._understand_caregiver_message(plan, message)
        understanding = self._apply_operational_context(plan, message, understanding)
        await self._caregiver_chat.broadcast(
            "agent_understanding",
            {
                "planId": plan.id,
                "message": understanding.acknowledgement,
                "requestedActions": understanding.requestedActions,
                "constraints": understanding.constraints.model_dump(mode="json", exclude_none=True),
            },
        )
        await self._caregiver_chat.broadcast(
            "conversation_message",
            {"planId": plan.id, "sender": "AI", "message": understanding.acknowledgement},
        )
        constraints_updated = self._planner.apply_constraints(plan, understanding.constraints)
        for action in dict.fromkeys(understanding.requestedActions):
            if action == "find_ambulance" and understanding.constraints.ambulanceAllowed is False:
                continue
            self._planner.queue_requested_action(plan, action)
        await self._caregiver_chat.broadcast(
            "constraints_updated",
            {
                "planId": plan.id,
                **understanding.constraints.model_dump(mode="json", exclude_none=True),
            },
        )
        changed = constraints_updated or bool(understanding.requestedActions)
        if changed:
            plan.executionGraph.append("Planner updated the execution plan from caregiver input.")
        await self._publish_plan(plan)
        return changed

    @staticmethod
    def _execution_context_summary(plan: ExecutionPlan) -> str:
        return (
            f"Selected doctor: {plan.selectedDoctor or 'none'}. "
            f"Plan status: {plan.status}. Current step: {plan.currentTask or 'none'}. "
            f"Constraints: {plan.currentConstraints.model_dump(exclude_none=True)}."
        )

    def _understand_caregiver_message(
        self, plan: ExecutionPlan, message: str
    ) -> CaregiverMessageUnderstanding:
        try:
            return self._constraint_extractor.understand(
                message, self._execution_context_summary(plan)
            )
        except TypeError:
            # Existing narrow test doubles intentionally accept only the message argument.
            return self._constraint_extractor.understand(message)

    def _answer_from_current_execution(self, plan: ExecutionPlan, message: str) -> str | None:
        normalized = message.lower().strip()
        asks_about_doctor = "doctor" in normalized and any(
            phrase in normalized
            for phrase in ("which", "what", "who", "chosen", "choose", "selected")
        )
        if asks_about_doctor:
            latest_result = next(
                (
                    task.result
                    for task in reversed(plan.tasks)
                    if task.action == "find_doctor" and task.result
                ),
                None,
            )
            if plan.selectedDoctor:
                return (
                    f"{plan.selectedDoctor} is the currently selected doctor. "
                    f"{latest_result or 'This choice matches the active emergency plan.'}"
                )
            return (
                "No doctor has been selected yet. The plan is currently waiting for "
                "the doctor search to complete."
            )
        if any(
            phrase in normalized
            for phrase in ("what happened", "what is happening", "current status")
        ):
            return (
                f"The emergency plan is {plan.status.lower()}. "
                f"Current step: {plan.currentTask or 'awaiting the next plan step'}."
            )
        return None

    def _apply_operational_context(
        self,
        plan: ExecutionPlan,
        message: str,
        understanding: CaregiverMessageUnderstanding,
    ) -> CaregiverMessageUnderstanding:
        """Adds only state-backed changes that the concise extraction response omits."""
        normalized = message.lower()
        constraints = understanding.constraints
        actions = list(understanding.requestedActions)
        acknowledgement = understanding.acknowledgement

        explicit_updates: dict[str, int | str] = {}
        if "female" in normalized and "doctor" in normalized:
            explicit_updates["doctorGender"] = "Female"
        if re.search(r"\bmale\b", normalized) and "doctor" in normalized:
            explicit_updates["doctorGender"] = "Male"
        budget_match = re.search(
            r"(?:under|below|less than|max(?:imum)?)[^0-9]{0,12}(\d+)\s*(?:bdt|taka)?",
            normalized,
        )
        if budget_match and "doctor" in normalized:
            explicit_updates["maxFee"] = int(budget_match.group(1))
        if explicit_updates:
            constraints = constraints.model_copy(update=explicit_updates)
            if "find_doctor" not in actions:
                actions.append("find_doctor")
            acknowledgement = (
                "Understood. Updating the active doctor search with your requirements."
            )

        reported_unavailable = self._reported_doctor_name(message)
        if "unavailable" in normalized and reported_unavailable:
            if reported_unavailable not in plan.rejectedDoctors:
                plan.rejectedDoctors.append(reported_unavailable)
            if "find_doctor" not in actions:
                actions.append("find_doctor")
            acknowledgement = (
                f"Understood. {reported_unavailable} is unavailable. "
                "Updating the active plan and searching for another doctor."
            )

        if "consultation fee" in normalized and "too high" in normalized:
            current_fee = self._selected_doctor_fee(plan)
            budget = max(0, current_fee - 1) if current_fee is not None else 1000
            constraints = constraints.model_copy(update={"maxFee": budget})
            if "find_doctor" not in actions:
                actions.append("find_doctor")
            acknowledgement = (
                f"Understood. I will search below BDT {budget} using the active doctor constraints."
            )

        if "another doctor" in normalized or "find another doctor" in normalized:
            if plan.selectedDoctor and plan.selectedDoctor not in plan.rejectedDoctors:
                plan.rejectedDoctors.append(plan.selectedDoctor)
            if "find_doctor" not in actions:
                actions.append("find_doctor")
            plan.executionGraph.append(
                "Caregiver requested another doctor; Replanning active doctor search."
            )
            acknowledgement = "Understood. Replanning the current emergency doctor search."

        return CaregiverMessageUnderstanding(
            constraints=constraints,
            requestedActions=actions,
            acknowledgement=acknowledgement
            or "The active emergency plan has been reviewed for your request.",
        )

    @staticmethod
    def _reported_doctor_name(message: str) -> str | None:
        match = re.search(r"\b(Dr\.?\s+[A-Za-z]+)\b", message, flags=re.IGNORECASE)
        if match is None:
            return None
        return " ".join(part.capitalize() for part in match.group(1).replace(".", "").split())

    @staticmethod
    def _selected_doctor_fee(plan: ExecutionPlan) -> int | None:
        for task in reversed(plan.tasks):
            if task.action != "find_doctor" or not task.result:
                continue
            match = re.search(r"BDT\s+(\d+)", task.result)
            if match:
                return int(match.group(1))
        return None

    @staticmethod
    def _caregiver_offer_message(plan: ExecutionPlan) -> str:
        doctor_result = next(
            (
                task.result
                for task in reversed(plan.tasks)
                if task.action == "find_doctor" and task.result
            ),
            None,
        )
        if doctor_result:
            return (
                f"Patient needs a doctor. {doctor_result} "
                "Would you like me to continue with this doctor?"
            )
        return "A doctor search is in progress. Would you like me to continue with the plan?"

    def _advance_session(self, plan: ExecutionPlan, reason: str) -> None:
        if plan.sessionId is not None:
            self._session_manager.advance_plan(plan, reason)

    async def _execute_task(
        self,
        plan: ExecutionPlan,
        task: PlanTask,
        assessment: ClinicalAssessment,
        context: AssessmentContext,
    ) -> tuple[ClinicalAssessment, AssessmentContext]:
        task.status = "RUNNING"
        plan.currentTask = task.action
        plan.executionGraph.append(f"{task.action} started.")
        await self._publish_plan(plan)
        if task.action == "notify_husband":
            await self._request_approval(plan, task, assessment, context)
            return assessment, context

        result = self._run_tool(task.action, assessment, context, plan.id, plan)
        task.result = result.summary
        task.status = "COMPLETED" if result.success else "FAILED"
        plan.executionGraph.append(result.summary)
        await self._caregiver_chat.broadcast(
            "tool_updated",
            {
                "planId": plan.id,
                "action": task.action,
                "success": result.success,
                "summary": result.summary,
            },
        )
        await self._caregiver_chat.broadcast(
            "conversation_message",
            {"planId": plan.id, "sender": "AI", "message": result.summary},
        )
        if not result.success:
            self._planner.record_failure(plan, task, result.summary)
            if task.action == "find_doctor" and plan.currentConstraints.model_dump(
                exclude_none=True
            ):
                await self._request_approval(
                    plan,
                    task,
                    assessment,
                    context,
                    "No doctor matches the constraints. Please adjust your preference or decline.",
                )
        event_type = {"find_doctor": "doctor_updated", "find_ambulance": "ambulance_updated"}.get(
            task.action
        )
        if event_type:
            await self._caregiver_chat.broadcast(event_type, {"planId": plan.id, **result.data})
            if task.action == "find_doctor" and result.success:
                doctor_name = result.data.get("doctorName")
                if isinstance(doctor_name, str):
                    plan.selectedDoctor = doctor_name
                    plan.executionGraph.append(f"New doctor selected: {doctor_name}.")
        if (
            task.action == "generate_report"
            and result.success
            and plan.doctorReviewStatus in {"PENDING", "REJECTED"}
        ):
            assessment, context = await self._request_doctor_review(
                plan, task, assessment, context, result
            )
        await self._publish_plan(plan)
        return assessment, context

    def _run_tool(
        self,
        action: str,
        assessment: ClinicalAssessment,
        context: AssessmentContext,
        plan_id: str,
        plan: ExecutionPlan,
    ) -> ToolResult:
        tool = self._registry.get(action)
        if tool is None:
            return ToolResult(success=False, summary=f"No local tool is registered for {action}.")
        if action == "find_doctor":
            return tool.execute(  # type: ignore[union-attr]
                constraints=plan.currentConstraints, excluded_names=plan.rejectedDoctors
            )
        if action == "generate_report":
            return tool.execute(assessment, context, plan_id)  # type: ignore[union-attr]
        return tool.execute()  # type: ignore[union-attr]

    async def _request_approval(
        self,
        plan: ExecutionPlan,
        task: PlanTask,
        assessment: ClinicalAssessment,
        context: AssessmentContext,
        message: str | None = None,
    ) -> None:
        task.status = "WAITING_APPROVAL"
        plan.status = "WAITING_APPROVAL"
        plan.currentTask = task.action
        await self._publish_plan(plan)
        caregiver_message = await self._caregiver_chat.request_approval(
            plan.id,
            message or self._caregiver_offer_message(plan),
        )
        if caregiver_message == "__REPLANNED__":
            return
        changed = await self._apply_caregiver_message(plan, caregiver_message)
        if changed:
            self._advance_session(plan, "Caregiver approval updated the execution context.")
        declined = plan.currentConstraints.approval is False
        doctor_rerun = task.action == "find_doctor" and task.status == "PENDING"
        if declined:
            task.status = "DECLINED"
            task.result = "Caregiver declined continuation."
        elif doctor_rerun:
            task.result = (
                "Constraints updated; searching again using the revised execution context."
            )
        elif task.action == "notify_husband":
            task.status = "COMPLETED"
            task.result = "Caregiver response recorded."
        plan.status = "DECLINED" if declined else "RUNNING"
        if not changed:
            plan.executionGraph.append("Caregiver approved continuation.")
        await self._publish_plan(plan)
        if changed and not declined:
            asyncio.create_task(self.execute(plan, assessment, context))

    async def _request_doctor_review(
        self,
        plan: ExecutionPlan,
        task: PlanTask,
        assessment: ClinicalAssessment,
        context: AssessmentContext,
        report: ToolResult,
    ) -> tuple[ClinicalAssessment, AssessmentContext]:
        plan.status = "WAITING_APPROVAL"
        plan.currentTask = "doctor_review"
        plan.doctorReviewStatus = "WAITING"
        plan.executionGraph.append("Doctor Review requested.")
        await self._publish_plan(plan)
        doctor_reply = await self._caregiver_chat.request_doctor_review(
            plan.id,
            {
                "patient": context.patient.label,
                "riskLevel": assessment.riskLevel,
                "summary": assessment.summary,
                "recommendation": assessment.recommendation,
                "timeline": plan.executionGraph,
                "reportPath": report.data.get("reportPath"),
            },
        )
        response = doctor_reply["response"]
        notes = doctor_reply.get("notes", "").strip()
        self._planner.apply_doctor_response(plan, response)
        self._advance_session(plan, "Doctor response updated the active plan.")
        if notes:
            summary = self._constraint_extractor.summarize_doctor_feedback(notes)
            plan.executionGraph.append("GPT-5.6 understood the doctor feedback.")
            self._planner.record_doctor_feedback(plan)
            await self._caregiver_chat.broadcast(
                "conversation_message", {"planId": plan.id, "sender": "AI", "message": summary}
            )
        elif response == "ACCEPT_CASE":
            await self._caregiver_chat.broadcast(
                "conversation_message",
                {
                    "planId": plan.id,
                    "sender": "AI",
                    "message": "Doctor confirmed the case. The emergency workflow will continue.",
                },
            )
        elif response == "REJECT_CASE":
            await self._caregiver_chat.broadcast(
                "conversation_message",
                {
                    "planId": plan.id,
                    "sender": "AI",
                    "message": "Doctor declined the case. Searching for another suitable doctor.",
                },
            )
        if response == "NEED_MORE_INFORMATION":
            await self._caregiver_chat.broadcast(
                "conversation_message",
                {
                    "planId": plan.id,
                    "sender": "AI",
                    "message": "The doctor needs more information. Please provide it to continue.",
                },
            )
            plan.status = "WAITING_APPROVAL"
            plan.currentTask = "caregiver_information"
            await self._publish_plan(plan)
            information = await self._caregiver_chat.request_approval(
                plan.id, "Please provide the additional information requested by the doctor."
            )
            if await self._apply_caregiver_message(plan, information):
                self._advance_session(plan, "Caregiver information updated the execution context.")
            updated_context = context.model_copy(
                update={"additionalInformation": [*context.additionalInformation, information]}
            )
            try:
                updated_assessment = self._assessment_service.assess(updated_context)
                self._planner.update_assessment(plan, updated_assessment, updated_context)
                assessment, context = updated_assessment, updated_context
                await self._caregiver_chat.broadcast(
                    "assessment_updated",
                    {
                        "planId": plan.id,
                        "riskLevel": assessment.riskLevel,
                        "summary": assessment.summary,
                    },
                )
            except AssessmentResponseError:
                plan.executionGraph.append(
                    "Assessment update was unavailable; existing assessment retained."
                )
        plan.status = "RUNNING"
        await self._publish_plan(plan)
        if plan.sessionId is not None:
            asyncio.create_task(self.execute(plan, assessment, context))
        return assessment, context

    async def _publish_plan(self, plan: ExecutionPlan) -> None:
        await self._caregiver_chat.broadcast("plan_updated", plan.model_dump(mode="json"))


tool_executor = ToolExecutor()


def get_tool_executor() -> ToolExecutor:
    return tool_executor
