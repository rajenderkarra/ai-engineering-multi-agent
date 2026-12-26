"""Deterministic tests for graph decision markers and routing."""

from types import SimpleNamespace

import pytest

from multi_agent.common.exceptions import DecisionMarkerError
from multi_agent.config.settings import Settings
from multi_agent.orchestration import order_routing as graph_routing

decision = graph_routing.decision
is_high_value = graph_routing.is_high_value
is_in_stock = graph_routing.is_in_stock
is_low_risk = graph_routing.is_low_risk
is_out_of_stock = graph_routing.is_out_of_stock
is_suspicious = graph_routing.is_suspicious


def make_state(node_id: str, message: str):
    node_result = SimpleNamespace(result=SimpleNamespace(message={"content": [{"text": message}]}))
    return SimpleNamespace(results={node_id: node_result})


@pytest.mark.parametrize(
    ("marker", "value", "condition"),
    [
        ("RISK_CATEGORY", "HIGH_VALUE", is_high_value),
        ("RISK_CATEGORY", "SUSPICIOUS", is_suspicious),
        ("RISK_CATEGORY", "LOW_RISK", is_low_risk),
        ("STOCK_STATUS", "IN_STOCK", is_in_stock),
        ("STOCK_STATUS", "OUT_OF_STOCK", is_out_of_stock),
    ],
)
def test_valid_marker_routes_only_to_its_matching_condition(marker, value, condition) -> None:
    node_id = "inventory_check" if marker == "STOCK_STATUS" else "risk_analysis"
    state = make_state(node_id, f"Explanation mentions other states.\n{marker}: {value}")
    assert condition(state) is True
    assert decision(state, node_id, marker) == value


def test_non_matching_valid_risk_route_is_false() -> None:
    assert is_high_value(make_state("risk_analysis", "RISK_CATEGORY: LOW_RISK")) is False


@pytest.mark.parametrize(
    "message",
    [
        "Explanation mentions HIGH_VALUE but has no final marker.",
        "RISK_CATEGORY: UNKNOWN",
        "RISK_CATEGORY: HIGH_VALUE\nA later line invalidates the decision",
    ],
)
def test_missing_or_invalid_marker_fails_closed(message) -> None:
    with pytest.raises(DecisionMarkerError):
        is_high_value(make_state("risk_analysis", message))


def test_graph_failure_or_missing_node_fails_closed() -> None:
    state = SimpleNamespace(results={})
    with pytest.raises(DecisionMarkerError):
        decision(state, "risk_analysis", "RISK_CATEGORY")


@pytest.mark.parametrize(
    "result",
    [
        "RISK_CATEGORY: LOW_RISK",
        SimpleNamespace(message="RISK_CATEGORY: LOW_RISK"),
    ],
)
def test_decision_accepts_supported_sdk_result_text_shapes(result) -> None:
    state = SimpleNamespace(results={"risk_analysis": SimpleNamespace(result=result)})
    assert decision(state, "risk_analysis", "RISK_CATEGORY") == "LOW_RISK"


def test_decision_rejects_failed_unreadable_and_unknown_results() -> None:
    failed = SimpleNamespace(
        results={"risk_analysis": SimpleNamespace(result=RuntimeError("failed"))}
    )
    unreadable = SimpleNamespace(results={"risk_analysis": SimpleNamespace(result=object())})
    with pytest.raises(DecisionMarkerError, match="failed"):
        decision(failed, "risk_analysis", "RISK_CATEGORY")
    with pytest.raises(DecisionMarkerError, match="readable"):
        decision(unreadable, "risk_analysis", "RISK_CATEGORY")
    with pytest.raises(ValueError, match="Unsupported"):
        decision(make_state("risk_analysis", "RISK_CATEGORY: LOW_RISK"), "risk_analysis", "OTHER")


def test_route_can_use_injected_provider_settings() -> None:
    state = make_state("risk_analysis", "RISK_CATEGORY: HIGH_VALUE")
    settings = Settings.from_env({"LLM_PROVIDER": "openai", "OPENAI_MODEL_ID": "test-model"})
    assert is_high_value(state, settings) is True
