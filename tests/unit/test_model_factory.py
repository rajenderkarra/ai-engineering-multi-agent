"""Model factory tests."""

from unittest.mock import patch

import pytest

from multi_agent.common.exceptions import ConfigurationError
from multi_agent.config.settings import Settings
from multi_agent.models.model_factory import create_model


def test_groq_model_configuration() -> None:
    settings = Settings.from_env({"GROQ_API_KEY": "test-groq", "GROQ_MODEL_ID": "groq-model"})
    with patch("multi_agent.models.model_factory.OpenAIModel") as factory:
        create_model(settings)
    factory.assert_called_once_with(
        client_args={
            "api_key": "test-groq",
            "base_url": "https://api.groq.com/openai/v1",
            "max_retries": 5,
        },
        model_id="groq-model",
        params={"extra_body": {"include_reasoning": False}},
    )


def test_openai_model_configuration() -> None:
    settings = Settings.from_env({"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "test-openai"})
    with patch("multi_agent.models.model_factory.OpenAIModel") as factory:
        create_model(settings)
    assert factory.call_args.kwargs["model_id"] == "gpt-4o-mini"
    assert factory.call_args.kwargs["params"] == {}
    assert factory.call_args.kwargs["client_args"]["base_url"] == "https://api.openai.com/v1"


def test_factory_requires_selected_provider_key() -> None:
    with pytest.raises(ConfigurationError, match="GROQ_API_KEY"):
        create_model(Settings.from_env({}))
