from services.ambulance_registry_tool import AmbulanceRegistryTool
from services.doctor_registry_tool import DoctorRegistryTool
from services.report_generator_tool import ReportGeneratorTool


class ToolRegistry:
    """Static action-to-tool mapping for this sprint's local demo tools."""

    def __init__(self) -> None:
        self._tools = {
            "find_doctor": DoctorRegistryTool(),
            "find_ambulance": AmbulanceRegistryTool(),
            "generate_report": ReportGeneratorTool(),
        }

    def get(self, action: str) -> object | None:
        return self._tools.get(action)


tool_registry = ToolRegistry()


def get_tool_registry() -> ToolRegistry:
    return tool_registry
