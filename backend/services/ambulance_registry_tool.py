from schemas.agent import ToolResult


class AmbulanceRegistryTool:
    """Selects the nearest available ambulance from the local demo registry."""

    _ambulances = (
        {"id": "AMB-101", "status": "Busy", "eta": 18, "distance": 4.8},
        {"id": "AMB-204", "status": "Available", "eta": 9, "distance": 2.1},
        {"id": "AMB-305", "status": "Available", "eta": 14, "distance": 3.6},
        {"id": "AMB-406", "status": "Offline", "eta": 0, "distance": 0.0},
    )

    def execute(self) -> ToolResult:
        available = [item for item in self._ambulances if item["status"] == "Available"]
        if not available:
            return ToolResult(success=False, summary="No available ambulance was found.")
        ambulance = min(available, key=lambda item: float(item["distance"]))
        return ToolResult(
            success=True,
            summary=(
                f"Ambulance {ambulance['id']} has been assigned. "
                f"Estimated arrival: {ambulance['eta']} minutes. Current status: Driver dispatched."
            ),
            data=ambulance,
        )
