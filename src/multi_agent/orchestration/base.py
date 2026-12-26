"""Shared orchestration logging."""

import logging
from typing import Any

from multi_agent.config.settings import Settings
from multi_agent.observability.logger import emit_trace


def log_execution(
    logger: logging.Logger,
    event: str,
    *,
    settings: Settings,
    **fields: Any,
) -> None:
    """Log an orchestration result using the shared redaction path."""
    emit_trace(
        logger,
        event,
        provider=settings.llm_provider,
        model_id=settings.model_id,
        include_content=settings.agent_trace_include_content,
        content_fields=frozenset({"task", "result", "final_result"}),
        **fields,
    )
