"""Rotating trace logger and safe structured event output."""

from __future__ import annotations

import logging
import logging.handlers
import pprint
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from multi_agent.config.settings import Settings
from multi_agent.observability.redaction import redact
from multi_agent.observability.trace_config import TraceConfig

TRACE_LOGGER_NAME = "multi_agent.trace"


def configure_trace_logger(
    settings: Settings | None = None,
    *,
    config: TraceConfig | None = None,
) -> logging.Logger:
    """Configure one UTF-8 rotating log handler for the selected trace file."""
    settings = settings or Settings.from_env()
    config = config or TraceConfig.from_settings(settings)
    logger = logging.getLogger(TRACE_LOGGER_NAME)
    logger.setLevel(getattr(logging, settings.log_level))
    logger.propagate = False
    if not config.enabled:
        logger.disabled = True
        return logger
    logger.disabled = False

    path = config.file_path or Path.home() / ".strands" / "logs" / "ai-engineering-multi-agent.log"
    resolved = str(path.expanduser().resolve())
    for existing in logger.handlers[:]:
        existing_path = getattr(existing, "_multi_agent_trace_path", None)
        if existing_path and existing_path != resolved:
            logger.removeHandler(existing)
            existing.close()
        elif existing_path == resolved:
            return logger
    try:
        path.expanduser().parent.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            path,
            maxBytes=config.max_bytes,
            backupCount=config.backup_count,
            encoding="utf-8",
        )
    except OSError:
        _fallback_logger().exception("Unable to configure the trace file; using stderr.")
        handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(message)s"))
    handler._multi_agent_trace_path = resolved
    logger.addHandler(handler)
    return logger


def emit_trace(
    logger: logging.Logger,
    event: str,
    *,
    agent: str = "system",
    provider: str = "unknown",
    model_id: str = "unknown",
    request_id: str | None = None,
    content_fields: frozenset[str] = frozenset(),
    include_content: bool = True,
    **fields: Any,
) -> None:
    """Write a timestamped event while isolating logging failures from agent work."""
    safe_fields: dict[str, Any] = {}
    for key, value in fields.items():
        if key in content_fields and not include_content:
            safe_fields[key] = "[content omitted]"
        else:
            safe_fields[key] = redact(value)
    timestamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
    parts = [
        timestamp,
        event.upper(),
        f"agent={redact(agent)}",
        f"provider={redact(provider)}",
        f"model={redact(model_id)}",
    ]
    if request_id:
        parts.append(f"request_id={redact(request_id)}")
    rendered = " | ".join(parts)
    if safe_fields:
        rendered += " | " + pprint.pformat(safe_fields, width=100, sort_dicts=False)
    try:
        logger.info(rendered)
    except Exception:
        _fallback_logger().exception("Trace logger failed while writing %s.", event)


def _fallback_logger() -> logging.Logger:
    """Return a fallback diagnostic logger that never propagates write failures."""
    logger = logging.getLogger("multi_agent.trace.errors")
    logger.setLevel(logging.WARNING)
    logger.propagate = True
    return logger
