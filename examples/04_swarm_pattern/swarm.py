"""Bounded collaborative swarm execution."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from strands import Agent
from strands.multiagent import Swarm

from multi_agent.agents.base import resolve_model
from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks
from multi_agent.observability.logger import configure_trace_logger
from multi_agent.orchestration.base import log_execution

from .agents import build_agents


@dataclass(frozen=True)
class SwarmOptions:
    """Safety limits for the game-design swarm."""

    max_handoffs: int = 20
    max_iterations: int = 20
    execution_timeout: float = 1200.0
    node_timeout: float = 300.0
    repetitive_handoff_detection_window: int = 8
    repetitive_handoff_min_unique_agents: int = 3


def build_swarm(
    *,
    model: Any = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
    options: SwarmOptions | None = None,
) -> tuple[Swarm, tuple[Agent, Agent, Agent, Agent]]:
    """Create the Strands swarm with bounded handoffs and a designer entry point."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    options = options or SwarmOptions()
    trace_hooks = trace_hooks or (
        AgentTraceHooks(settings) if settings.agent_trace_enabled else None
    )
    agents = build_agents(model=model, settings=settings, trace_hooks=trace_hooks)
    swarm = Swarm(
        list(agents),
        entry_point=agents[0],
        max_handoffs=options.max_handoffs,
        max_iterations=options.max_iterations,
        execution_timeout=options.execution_timeout,
        node_timeout=options.node_timeout,
        repetitive_handoff_detection_window=options.repetitive_handoff_detection_window,
        repetitive_handoff_min_unique_agents=options.repetitive_handoff_min_unique_agents,
    )
    return swarm, agents


def run_design(
    task: str,
    *,
    model: Any = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
    options: SwarmOptions | None = None,
) -> Any:
    """Run the game-level design task and trace the SDK's handoff history."""
    settings = settings or Settings.from_env()
    swarm, _ = build_swarm(
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
        options=options,
    )
    logger = configure_trace_logger(settings)
    started = time.perf_counter()
    log_execution(logger, "SWARM_EXECUTION_START", settings=settings, task=task)
    try:
        result = swarm(task)
    except Exception as exc:
        log_execution(
            logger,
            "SWARM_EXECUTION_COMPLETE",
            settings=settings,
            duration_seconds=round(time.perf_counter() - started, 3),
            status="error",
            error_type=type(exc).__name__,
        )
        raise
    chain = [node.node_id for node in result.node_history]
    log_execution(
        logger,
        "SWARM_EXECUTION_COMPLETE",
        settings=settings,
        duration_seconds=round(time.perf_counter() - started, 3),
        status=str(result.status),
        handoff_chain=chain,
        iterations=result.execution_count,
        sdk_execution_time_ms=result.execution_time,
    )
    return result
