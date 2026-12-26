"""Tests for shared orchestration event logging."""

from multi_agent.config.settings import Settings
from multi_agent.orchestration.base import log_execution


class MemoryLogger:
    def __init__(self) -> None:
        self.messages = []

    def info(self, message: str) -> None:
        self.messages.append(message)


def test_orchestration_logs_metadata_and_omits_task_content() -> None:
    logger = MemoryLogger()
    settings = Settings.from_env(
        {
            "LLM_PROVIDER": "openai",
            "OPENAI_MODEL_ID": "test-model",
            "AGENT_TRACE_INCLUDE_CONTENT": "false",
        }
    )
    log_execution(
        logger,
        "GRAPH_EXECUTION_START",
        settings=settings,
        agent="order_graph",
        task="sensitive order payload",
    )
    message = logger.messages[0]
    assert "GRAPH_EXECUTION_START" in message
    assert "provider=openai" in message
    assert "model=test-model" in message
    assert "sensitive order payload" not in message
    assert "[content omitted]" in message
