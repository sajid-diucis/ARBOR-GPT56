from datetime import UTC, datetime
from html import escape
from pathlib import Path

from schemas.agent import ToolResult
from schemas.assessment import AssessmentContext, ClinicalAssessment


class ReportGeneratorTool:
    """Generates a local HTML decision-support report for the live demo."""

    def execute(
        self, assessment: ClinicalAssessment, context: AssessmentContext, plan_id: str
    ) -> ToolResult:
        report_directory = Path(__file__).resolve().parents[2] / "assets" / "reports"
        report_directory.mkdir(parents=True, exist_ok=True)
        report_path = report_directory / f"assessment-{plan_id}.html"
        timestamp = datetime.now(UTC).isoformat()
        reasoning = "".join(f"<li>{escape(step)}</li>" for step in assessment.reasoningSteps)
        html = (
            "<!doctype html><html><body><h1>CareBridge Assessment Report</h1>"
            f"<p><strong>Timestamp:</strong> {escape(timestamp)}</p>"
            f"<p><strong>Patient:</strong> {escape(context.patient.label)}</p>"
            f"<p><strong>Assessment:</strong> {escape(assessment.summary)}</p>"
            f"<h2>Reasoning</h2><ul>{reasoning}</ul>"
            f"<p><strong>Recommendation:</strong> {escape(assessment.recommendation)}</p>"
            "</body></html>"
        )
        report_path.write_text(html, encoding="utf-8")
        return ToolResult(
            success=True,
            summary="Assessment report generated.",
            data={"reportPath": str(report_path)},
        )
