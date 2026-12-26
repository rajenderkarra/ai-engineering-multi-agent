"""Fail-closed business routing for the order-processing graph."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping

from strands.multiagent.graph import GraphState

from multi_agent.common.exceptions import DecisionMarkerError
from multi_agent.config.settings import Settings
from multi_agent.observability.logger import emit_trace

_VALID_DECISIONS = {
    "RISK_CATEGORY": {"HIGH_VALUE", "SUSPICIOUS", "LOW_RISK"},
    "STOCK_STATUS": {"IN_STOCK", "OUT_OF_STOCK"},
}


def _result_text(state: GraphState, node_id: str) -> str:
    """Extract assistant text from the SDK's graph node result."""
    node_result = state.results.get(node_id)
    if node_result is None:
        raise DecisionMarkerError(f"Graph node '{node_id}' did not produce a decision.")
    result = getattr(node_result, "result", node_result)
    if isinstance(result, Exception):
        raise DecisionMarkerError(f"Graph node '{node_id}' failed before producing a decision.")
    message = getattr(result, "message", None)
    if isinstance(message, str):
        return message
    content = message.get("content") if isinstance(message, Mapping) else None
    if isinstance(content, list):
        return "\n".join(
            block["text"]
            for block in content
            if isinstance(block, Mapping) and isinstance(block.get("text"), str)
        )
    if isinstance(result, str):
        return result
    raise DecisionMarkerError(f"Graph node '{node_id}' returned no readable decision.")


def decision(state: GraphState, node_id: str, label: str) -> str:
    """Read and validate the final decision marker from a graph node."""
    if label not in _VALID_DECISIONS:
        raise ValueError(f"Unsupported decision marker: {label}.")
    text = _result_text(state, node_id)
    final_line = next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "")
    prefix = f"{label}:"
    if not final_line.startswith(prefix):
        raise DecisionMarkerError(
            f"Graph node '{node_id}' must end with a '{label}: VALUE' decision marker."
        )
    match = re.fullmatch(rf"{re.escape(label)}:\s*([A-Z_]+)", final_line)
    if not match or match.group(1) not in _VALID_DECISIONS[label]:
        raise DecisionMarkerError(f"Graph node '{node_id}' returned an invalid {label} value.")
    return match.group(1)


def _route(
    state: GraphState,
    node_id: str,
    label: str,
    expected: str,
    settings: Settings | None = None,
) -> bool:
    value = decision(state, node_id, label)
    selected = value == expected
    settings = settings or Settings.from_env()
    emit_trace(
        logging.getLogger("multi_agent.trace"),
        "GRAPH_ROUTE",
        agent=node_id,
        provider=settings.llm_provider,
        model_id=settings.model_id,
        decision=value,
        condition=expected,
        selected=selected,
    )
    return selected


def is_high_value(state: GraphState, settings: Settings | None = None) -> bool:
    """Route high-value orders to manual review."""
    return _route(state, "risk_analysis", "RISK_CATEGORY", "HIGH_VALUE", settings)


def is_suspicious(state: GraphState, settings: Settings | None = None) -> bool:
    """Route suspicious orders to fraud checks."""
    return _route(state, "risk_analysis", "RISK_CATEGORY", "SUSPICIOUS", settings)


def is_low_risk(state: GraphState, settings: Settings | None = None) -> bool:
    """Route low-risk orders directly to inventory."""
    return _route(state, "risk_analysis", "RISK_CATEGORY", "LOW_RISK", settings)


def is_in_stock(state: GraphState, settings: Settings | None = None) -> bool:
    """Route available items to the simulated shipping step."""
    return _route(state, "inventory_check", "STOCK_STATUS", "IN_STOCK", settings)


def is_out_of_stock(state: GraphState, settings: Settings | None = None) -> bool:
    """Route unavailable items to the simulated refund step."""
    return _route(state, "inventory_check", "STOCK_STATUS", "OUT_OF_STOCK", settings)
