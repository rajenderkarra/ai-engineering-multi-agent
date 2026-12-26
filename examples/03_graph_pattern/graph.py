"""Explicit, auditable order-routing graph."""

from __future__ import annotations

import time
from typing import Any

from strands.multiagent.graph import Graph, GraphBuilder

from multi_agent.agents.base import resolve_model
from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks
from multi_agent.observability.logger import configure_trace_logger
from multi_agent.orchestration.base import log_execution
from multi_agent.orchestration.order_routing import (
    is_high_value,
    is_in_stock,
    is_low_risk,
    is_out_of_stock,
    is_suspicious,
)

from .agents import build_agents


def build_graph(
    *,
    model: Any = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
) -> Graph:
    """Build the six-node order graph and its original conditional edges."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    trace_hooks = trace_hooks or (
        AgentTraceHooks(settings) if settings.agent_trace_enabled else None
    )
    agents = build_agents(model=model, settings=settings, trace_hooks=trace_hooks)
    builder = GraphBuilder()
    for node_id, agent in agents.items():
        builder.add_node(agent, node_id)

    builder.add_edge(
        "risk_analysis",
        "manual_review",
        condition=lambda state: is_high_value(state, settings),
    )
    builder.add_edge(
        "risk_analysis",
        "fraud_check",
        condition=lambda state: is_suspicious(state, settings),
    )
    builder.add_edge(
        "risk_analysis",
        "inventory_check",
        condition=lambda state: is_low_risk(state, settings),
    )
    builder.add_edge("manual_review", "inventory_check")
    builder.add_edge("fraud_check", "inventory_check")
    builder.add_edge(
        "inventory_check",
        "shipping",
        condition=lambda state: is_in_stock(state, settings),
    )
    builder.add_edge(
        "inventory_check",
        "refund",
        condition=lambda state: is_out_of_stock(state, settings),
    )
    builder.set_entry_point("risk_analysis")
    builder.set_max_node_executions(10)
    builder.set_execution_timeout(300.0)
    builder.set_node_timeout(120.0)
    if trace_hooks and settings.agent_trace_enabled:
        builder.set_hook_providers([trace_hooks])
    return builder.build()


def run_order(
    graph: Graph,
    task: str,
    *,
    settings: Settings | None = None,
) -> Any:
    """Run one order and trace its SDK-reported path and status."""
    settings = settings or Settings.from_env()
    logger = configure_trace_logger(settings)
    started = time.perf_counter()
    log_execution(logger, "GRAPH_EXECUTION_START", settings=settings, task=task)
    try:
        result = graph(task)
    except Exception as exc:
        log_execution(
            logger,
            "GRAPH_EXECUTION_COMPLETE",
            settings=settings,
            duration_seconds=round(time.perf_counter() - started, 3),
            status="error",
            error_type=type(exc).__name__,
        )
        raise
    path = [node.node_id for node in result.execution_order]
    log_execution(
        logger,
        "GRAPH_EXECUTION_COMPLETE",
        settings=settings,
        duration_seconds=round(time.perf_counter() - started, 3),
        status=str(result.status),
        execution_order=path,
        execution_count=result.execution_count,
    )
    return result
