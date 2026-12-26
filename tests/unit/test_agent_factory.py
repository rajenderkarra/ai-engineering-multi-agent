"""Shared agent construction tests."""

from unittest.mock import patch

from strands.models.openai import OpenAIModel

from multi_agent.agents.base import create_agent, resolve_model
from multi_agent.config.settings import Settings


def test_model_resolution_reuses_injected_instance() -> None:
    settings = Settings.from_env({})
    model = object()
    assert resolve_model(model, settings) is model


def test_agent_factory_creates_a_model_only_when_not_injected() -> None:
    settings = Settings.from_env({"AGENT_TRACE_ENABLED": "false"})
    model = OpenAIModel(
        client_args={"api_key": "test-key", "base_url": "https://example.invalid/v1"},
        model_id="test-model",
    )
    with patch("multi_agent.agents.base.create_model", return_value=model) as factory:
        agent = create_agent(
            name="factory_test",
            system_prompt="test",
            settings=settings,
        )
    factory.assert_called_once_with(settings)
    assert agent.model is model
