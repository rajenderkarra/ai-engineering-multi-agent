"""Configuration validation tests."""

import pytest

from multi_agent.common.exceptions import ConfigurationError
from multi_agent.config.settings import Settings


def test_groq_is_default_and_optional_keys_are_not_required() -> None:
    settings = Settings.from_env({})
    assert settings.llm_provider == "groq"
    assert settings.model_id == "openai/gpt-oss-120b"
    assert settings.tavily_api_key is None
    assert settings.alpha_vantage_api_key is None


def test_provider_specific_settings_are_loaded() -> None:
    settings = Settings.from_env(
        {
            "LLM_PROVIDER": " OPENAI ",
            "OPENAI_API_KEY": "openai-test",
            "OPENAI_MODEL_ID": "custom-model",
            "OPENAI_BASE_URL": "https://example.test/v1",
        }
    )
    assert settings.llm_provider == "openai"
    assert settings.model_id == "custom-model"
    assert settings.base_url == "https://example.test/v1"


def test_invalid_provider_is_rejected() -> None:
    with pytest.raises(ConfigurationError, match="LLM_PROVIDER"):
        Settings.from_env({"LLM_PROVIDER": "other"})


def test_missing_selected_provider_key_has_clear_error() -> None:
    with pytest.raises(ConfigurationError, match="GROQ_API_KEY"):
        Settings.from_env({}).require_llm_api_key()
    with pytest.raises(ConfigurationError, match="GROQ_API_KEY"):
        Settings.from_env({"GROQ_API_KEY": "  "}).require_llm_api_key()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("GROQ_MODEL_ID", ""),
        ("GROQ_BASE_URL", " "),
    ],
)
def test_selected_model_configuration_cannot_be_empty(name, value) -> None:
    with pytest.raises(ConfigurationError, match=name):
        Settings.from_env({name: value})


def test_boolean_and_log_level_are_validated() -> None:
    with pytest.raises(ConfigurationError, match="AGENT_TRACE_ENABLED"):
        Settings.from_env({"AGENT_TRACE_ENABLED": "sometimes"})
    with pytest.raises(ConfigurationError, match="LOG_LEVEL"):
        Settings.from_env({"LOG_LEVEL": "LOUD"})


def test_trace_file_is_expanded_to_a_path() -> None:
    settings = Settings.from_env({"AGENT_TRACE_FILE": "~/trace.log"})
    assert settings.agent_trace_file is not None
    assert settings.agent_trace_file.name == "trace.log"
