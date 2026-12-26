"""Helpers for consistent Strands agent construction."""

from typing import Any

from strands import Agent
from strands.models.model import Model

from multi_agent.config.settings import Settings
from multi_agent.models.model_factory import create_model
from multi_agent.observability.agent_hooks import AgentTraceHooks


def resolve_model(
    model: Model | str | None,
    settings: Settings,
) -> Model | str:
    """Create one configured model when a caller does not inject one."""
    return model if model is not None else create_model(settings)


def create_agent(
    *,
    name: str,
    system_prompt: str,
    description: str | None = None,
    tools: list[Any] | None = None,
    model: Model | str | None = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
) -> Agent:
    """Create a named agent with shared model configuration and tracing."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    hooks = [trace_hooks] if trace_hooks and settings.agent_trace_enabled else None
    return Agent(
        name=name,
        description=description,
        model=model,
        system_prompt=system_prompt,
        tools=tools or [],
        hooks=hooks,
        callback_handler=None,
    )
