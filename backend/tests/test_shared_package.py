from carebridge_shared import ApiError, EventEnvelope, ValidationIssue


def test_shared_package_imports() -> None:
    error = ApiError(code="validation_error", message="Invalid input", correlation_id="test")
    event = EventEnvelope(id="event", event_type="test", occurred_at="now", payload={})
    issue = ValidationIssue(field="field", message="Required")

    assert error.code == "validation_error"
    assert event.event_type == "test"
    assert issue.field == "field"
