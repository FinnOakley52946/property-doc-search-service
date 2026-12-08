from service.models import SearchMatch
from service.search_pipeline import decide_property_action


def test_urgent_maintenance_request_dispatches_now() -> None:
    matches = [
        SearchMatch(
            document_id="doc-1001",
            document_type="maintenance_request",
            score=0.98,
            snippet="Tenant reports an active water leak from the ceiling in unit 4B and requests immediate help.",
        )
    ]

    decision, answer = decide_property_action(
        "Is the leaking ceiling urgent, and what unit is it in?",
        matches,
    )

    assert decision.value == "dispatch_now"
    assert "Urgent maintenance request" in answer
    assert "4B" in answer
