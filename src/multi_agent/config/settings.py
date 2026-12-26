"""Centralized environment-backed settings."""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from multi_agent.common.exceptions import ConfigurationError


def _read_bool(value: str, name: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ConfigurationError(f"{name} must be a boolean value (true or false).")


def _optional_setting(values: Mapping[str, str], name: str) -> str | None:
    value = values.get(name, "").strip()
    return value or None


@dataclass(frozen=True)
class Settings:
    """Settings for providers, optional tools and agent tracing."""

    llm_provider: str = "groq"
    groq_api_key: str | None = field(default=None, repr=False)
    groq_model_id: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    openai_api_key: str | None = field(default=None, repr=False)
    openai_model_id: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    tavily_api_key: str | None = field(default=None, repr=False)
    alpha_vantage_api_key: str | None = field(default=None, repr=False)
    agent_trace_enabled: bool = True
    agent_trace_file: Path | None = None
    agent_trace_include_content: bool = True
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        """Create settings from process environment or an explicit mapping."""
        if environ is None:
            load_dotenv()
            values: Mapping[str, str] = os.environ
        else:
            values = environ

        provider = values.get("LLM_PROVIDER", "groq").strip().lower()
        if provider not in {"groq", "openai"}:
            raise ConfigurationError("LLM_PROVIDER must be either 'groq' or 'openai'.")

        groq_model_id = values.get("GROQ_MODEL_ID", "openai/gpt-oss-120b").strip()
        groq_base_url = values.get("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip()
        openai_model_id = values.get("OPENAI_MODEL_ID", "gpt-4o-mini").strip()
        openai_base_url = values.get("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
        selected_model_id = groq_model_id if provider == "groq" else openai_model_id
        selected_base_url = groq_base_url if provider == "groq" else openai_base_url
        if not selected_model_id:
            variable = "GROQ_MODEL_ID" if provider == "groq" else "OPENAI_MODEL_ID"
            raise ConfigurationError(f"{variable} cannot be empty.")
        if not selected_base_url:
            variable = "GROQ_BASE_URL" if provider == "groq" else "OPENAI_BASE_URL"
            raise ConfigurationError(f"{variable} cannot be empty.")

        log_level = values.get("LOG_LEVEL", "INFO").strip().upper()
        if log_level not in logging.getLevelNamesMapping():
            raise ConfigurationError("LOG_LEVEL must be a standard Python logging level.")

        trace_file_value = values.get("AGENT_TRACE_FILE", "").strip()
        return cls(
            llm_provider=provider,
            groq_api_key=_optional_setting(values, "GROQ_API_KEY"),
            groq_model_id=groq_model_id,
            groq_base_url=groq_base_url,
            openai_api_key=_optional_setting(values, "OPENAI_API_KEY"),
            openai_model_id=openai_model_id,
            openai_base_url=openai_base_url,
            tavily_api_key=_optional_setting(values, "TAVILY_API_KEY"),
            alpha_vantage_api_key=_optional_setting(values, "ALPHA_VANTAGE_API_KEY"),
            agent_trace_enabled=_read_bool(
                values.get("AGENT_TRACE_ENABLED", "true"), "AGENT_TRACE_ENABLED"
            ),
            agent_trace_file=Path(trace_file_value).expanduser() if trace_file_value else None,
            agent_trace_include_content=_read_bool(
                values.get("AGENT_TRACE_INCLUDE_CONTENT", "true"),
                "AGENT_TRACE_INCLUDE_CONTENT",
            ),
            log_level=log_level,
        )

    @property
    def model_id(self) -> str:
        """Return the model ID for the selected provider."""
        return self.groq_model_id if self.llm_provider == "groq" else self.openai_model_id

    @property
    def base_url(self) -> str:
        """Return the base URL for the selected provider."""
        return self.groq_base_url if self.llm_provider == "groq" else self.openai_base_url

    def require_llm_api_key(self) -> str:
        """Return the selected provider key or raise a safe configuration error."""
        key = self.groq_api_key if self.llm_provider == "groq" else self.openai_api_key
        if not key:
            variable = "GROQ_API_KEY" if self.llm_provider == "groq" else "OPENAI_API_KEY"
            raise ConfigurationError(
                f"{variable} is required to create the {self.llm_provider} model. "
                "Set it in the environment or the project .env file."
            )
        return key
