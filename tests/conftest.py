"""Common test fixtures."""

import pytest

from multi_agent.config.settings import Settings


@pytest.fixture
def groq_settings() -> Settings:
    """Provide deterministic settings without reading local credentials."""
    return Settings.from_env(
        {
            "LLM_PROVIDER": "groq",
            "GROQ_API_KEY": "test-groq-key",
            "TAVILY_API_KEY": "test-tavily-key",
            "AGENT_TRACE_ENABLED": "false",
            "AGENT_TRACE_INCLUDE_CONTENT": "false",
        }
    )
