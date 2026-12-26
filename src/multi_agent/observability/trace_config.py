"""Trace configuration derived from application settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from multi_agent.config.settings import Settings


@dataclass(frozen=True)
class TraceConfig:
    """Runtime options for trace output and payload inclusion."""

    enabled: bool = True
    file_path: Path | None = None
    include_content: bool = True
    max_bytes: int = 10_000_000
    backup_count: int = 3

    @classmethod
    def from_settings(cls, settings: Settings) -> TraceConfig:
        """Create trace options using the configured path or safe default."""
        default_path = Path.home() / ".strands" / "logs" / "ai-engineering-multi-agent.log"
        return cls(
            enabled=settings.agent_trace_enabled,
            file_path=settings.agent_trace_file or default_path,
            include_content=settings.agent_trace_include_content,
        )
