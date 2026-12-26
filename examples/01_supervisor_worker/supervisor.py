"""Execution wrapper for market research questions."""

import time
from typing import Any

from multi_agent.agents.base import resolve_model
from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks
from multi_agent.observability.logger import configure_trace_logger
from multi_agent.orchestration.base import log_execution

from .agents import build_agents


def run_research(
    question: str,
    *,
    model: Any = None,
    settings: Settings | None = None,
    hooks: AgentTraceHooks | None = None,
) -> Any:
    """Run one user question through the specialist workers and supervisor."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    hooks = hooks or (AgentTraceHooks(settings) if settings.agent_trace_enabled else None)
    logger = configure_trace_logger(settings)
    *_, supervisor = build_agents(model=model, settings=settings, trace_hooks=hooks)
    started = time.perf_counter()
    log_execution(
        logger,
        "SUPERVISOR_EXECUTION_START",
        settings=settings,
        agent="research_supervisor",
        task=question,
    )
    try:
        result = supervisor(question)
    except Exception as exc:
        log_execution(
            logger,
            "SUPERVISOR_EXECUTION_COMPLETE",
            settings=settings,
            agent="research_supervisor",
            duration_seconds=round(time.perf_counter() - started, 3),
            status="error",
            error_type=type(exc).__name__,
        )
        raise
    log_execution(
        logger,
        "SUPERVISOR_EXECUTION_COMPLETE",
        settings=settings,
        agent="research_supervisor",
        duration_seconds=round(time.perf_counter() - started, 3),
        status="success",
    )
    return result
