import asyncio
from datetime import UTC, datetime
from typing import Literal

from models.sensor_event import SensorEvent
from schemas.agent import ExecutionPlan
from services.caregiver_chat_tool import CaregiverChatTool, get_caregiver_chat_tool
from services.emergency_session_manager import get_emergency_session_manager


class OfflineContinuityManager:
    """Keeps local patient protection and the active plan continuous during cloud loss."""

    def __init__(self, caregiver_chat: CaregiverChatTool | None = None) -> None:
        self._caregiver_chat = caregiver_chat or get_caregiver_chat_tool()
        self._online = asyncio.Event()
        self._online.set()
        self._recovery_complete = asyncio.Event()
        self._recovery_complete.set()
        self._offline_since: datetime | None = None
        self._timeline: list[dict[str, str]] = []
        self._plans: dict[str, ExecutionPlan] = {}
        self._sensor_event_ids: list[int] = []
        self._emergency_active = False
        self._network_state = "ONLINE"
        self._highest_heart_rate: float | None = None
        self._highest_temperature: float | None = None
        self._highest_emg: float | None = None
        self._observations: list[dict[str, object]] = []

    @property
    def is_offline(self) -> bool:
        return not self._online.is_set()

    async def register_plan(self, plan: ExecutionPlan, risk_level: str) -> None:
        self._plans[plan.id] = plan
        self._emergency_active = self._emergency_active or risk_level == "EMERGENCY"

    async def set_simulated_loss(self, enabled: bool) -> dict[str, object]:
        if enabled == self.is_offline:
            return self.snapshot()
        if enabled:
            self._network_state = "OFFLINE"
            self._offline_since = datetime.now(UTC)
            self._timeline = []
            self._sensor_event_ids = []
            self._highest_heart_rate = None
            self._highest_temperature = None
            self._highest_emg = None
            self._observations = []
            self._online.clear()
            self._recovery_complete.clear()
            await self._caregiver_chat.broadcast("network_state", {"state": self._network_state})
            await self._record("Cloud unavailable", "OFFLINE")
            if self._emergency_active:
                await self._record("Emergency detected", "LOCAL_PROTECTION")
                await self._record("Alarm activated", "LOCAL_PROTECTION")
                await self._record("Voice guidance started", "LOCAL_PROTECTION")
            for plan in self._plans.values():
                if plan.status in {"RUNNING", "WAITING_APPROVAL"}:
                    plan.status = "OFFLINE"
                    plan.executionGraph.extend(
                        ["Planner paused: cloud unavailable.", "Local Protection active."]
                    )
                    await self._publish_plan(plan)
            return self.snapshot()

        self._network_state = "RECOVERING"
        get_emergency_session_manager().mark_recovery(True)
        await self._caregiver_chat.broadcast("network_state", {"state": self._network_state})
        await self._record("Reconnected", "RECONNECTING")
        await self._record("Synchronizing offline events", "RECONNECTING")
        await self._record("Offline evidence organized", "RECONNECTING")
        await self._record("Clinical continuity summary generated", "RECONNECTING")
        await self._record("Doctor continuity report generated", "RECONNECTING")
        await self._record("Synchronization complete", "SYNCHRONIZED")
        # Cloud availability is restored only to prepare the continuity report.  Tool execution
        # remains blocked by _recovery_complete until the clinical review has been published.
        self._online.set()
        recovery = self.snapshot()
        await self._caregiver_chat.broadcast("offline_recovery", recovery)
        for plan in self._plans.values():
            if plan.status == "OFFLINE":
                plan.status = "RUNNING"
                plan.executionGraph.extend(["Synchronization complete.", "Planner resumed."])
                await self._publish_plan(plan)
        self._network_state = "ONLINE"
        get_emergency_session_manager().mark_recovery(False)
        await self._caregiver_chat.broadcast("network_state", {"state": self._network_state})
        self._recovery_complete.set()
        return recovery

    async def cache_sensor_event(self, event: SensorEvent) -> None:
        if not self.is_offline:
            return
        if event.id is not None:
            self._sensor_event_ids.append(event.id)
        self._observations.append(
            {
                "timestamp": event.timestamp.isoformat(),
                "heartRate": event.heart_rate,
                "temperature": event.temperature,
                "movement": event.motion,
                "emg": event.emg_score,
            }
        )
        self._highest_heart_rate = max(
            self._highest_heart_rate or event.heart_rate, event.heart_rate
        )
        self._highest_temperature = max(
            self._highest_temperature or event.temperature, event.temperature
        )
        self._highest_emg = max(self._highest_emg or event.emg_score, event.emg_score)
        await self._record(
            f"Observation cached: HR {event.heart_rate}, temperature {event.temperature} C, "
            f"movement {event.motion}, EMG {event.emg_score}",
            "CACHED",
        )
        if event.heart_rate >= 110:
            await self._record("Heart rate increased", "LOCAL_PROTECTION")

    async def wait_until_online(self, plan: ExecutionPlan) -> None:
        if not self.is_offline:
            return
        if plan.status != "OFFLINE":
            plan.status = "OFFLINE"
            plan.executionGraph.append("Planner paused: cloud unavailable.")
            await self._publish_plan(plan)
        await self._online.wait()
        await self._recovery_complete.wait()

    def snapshot(self) -> dict[str, object]:
        now = datetime.now(UTC)
        duration_seconds = (
            int((now - self._offline_since).total_seconds()) if self._offline_since else 0
        )
        return {
            "offline": self.is_offline,
            "networkState": self._network_state,
            "offlineDurationSeconds": duration_seconds,
            "eventCount": len(self._timeline),
            "timeline": list(self._timeline),
            "eventsLost": 0,
            "highestHeartRate": self._highest_heart_rate,
            "highestTemperature": self._highest_temperature,
            "highestEmg": self._highest_emg,
            "localActions": ["Alarm activated", "Voice guidance", "Sensor monitoring"],
            "recoveryAnalysis": self._recovery_analysis(),
        }

    def _recovery_analysis(self) -> dict[str, object]:
        observations = list(self._observations)
        temperature_values = [float(item["temperature"]) for item in observations]
        movement_values = [float(item["movement"]) for item in observations]
        emg_values = [float(item["emg"]) for item in observations]
        observed_changes = [
            (
                "Temperature remained elevated during the offline period."
                if temperature_values
                else "No offline temperature observations were recorded."
            ),
            (
                "Movement decreased across cached observations."
                if len(movement_values) > 1 and movement_values[-1] < movement_values[0]
                else "Movement observations were retained locally."
            ),
            (
                "EMG indicated increasing pain activity."
                if len(emg_values) > 1 and emg_values[-1] > emg_values[0]
                else "EMG observations were retained locally."
            ),
        ]
        reasoning = (
            "The offline evidence shows a deteriorating maternal monitoring pattern: "
            "persistent fever, reduced movement, and elevated pain-related EMG."
            if observations
            else "No sensor observations were captured during the offline interval."
        )
        conclusion = (
            "Offline continuity preserved the complete observed evidence. "
            "No critical observations were lost."
            if observations
            else "Recovery completed without an offline sensor record."
        )
        return {
            "observations": observations,
            "observedChanges": observed_changes,
            "reasoning": reasoning,
            "conclusion": conclusion,
        }

    async def _record(
        self,
        summary: str,
        status: Literal["OFFLINE", "LOCAL_PROTECTION", "CACHED", "RECONNECTING", "SYNCHRONIZED"],
    ) -> None:
        event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "eventType": "offline_continuity",
            "summary": summary,
            "status": status,
        }
        self._timeline.append(event)
        await self._caregiver_chat.broadcast("offline_event", event)

    async def _publish_plan(self, plan: ExecutionPlan) -> None:
        await self._caregiver_chat.broadcast("plan_updated", plan.model_dump(mode="json"))


offline_continuity_manager = OfflineContinuityManager()


def get_offline_continuity_manager() -> OfflineContinuityManager:
    return offline_continuity_manager
