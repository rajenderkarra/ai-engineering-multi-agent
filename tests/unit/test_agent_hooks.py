"""Lifecycle tracing tests using SDK event objects and fake loggers."""

import logging
import re
import threading
from types import SimpleNamespace

from strands.hooks.events import (
    AfterInvocationEvent,
    AfterModelCallEvent,
    AfterToolCallEvent,
    BeforeInvocationEvent,
    BeforeModelCallEvent,
    BeforeToolCallEvent,
)

from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks
from multi_agent.observability.logger import configure_trace_logger
from multi_agent.observability.trace_config import TraceConfig


class MemoryLogger:
    def __init__(self) -> None:
        self.messages: list[str] = []
        self.lock = threading.Lock()

    def info(self, message: str) -> None:
        with self.lock:
            self.messages.append(message)


def make_hooks(include_content: bool = True) -> tuple[AgentTraceHooks, MemoryLogger]:
    logger = MemoryLogger()
    settings = Settings.from_env(
        {
            "LLM_PROVIDER": "groq",
            "GROQ_API_KEY": "test-key",
            "AGENT_TRACE_ENABLED": "true",
            "AGENT_TRACE_INCLUDE_CONTENT": str(include_content).lower(),
        }
    )
    return AgentTraceHooks(settings, logger=logger), logger


def test_invocation_model_and_tool_lifecycle_are_correlated() -> None:
    hooks, logger = make_hooks()
    agent = SimpleNamespace(name="demo_agent", system_prompt="private system prompt", messages=[])
    state: dict[str, object] = {}
    invocation_context = object()
    hooks.before_invocation(
        BeforeInvocationEvent(
            agent=agent,
            messages=["user prompt"],
            invocation_state=state,
            invocation_context=invocation_context,
        )
    )
    hooks.before_model_call(
        BeforeModelCallEvent(
            agent=agent,
            invocation_state=state,
            invocation_context=invocation_context,
        )
    )
    request_id = state["_multi_agent_trace_request_id"]
    response = AfterModelCallEvent.ModelStopResponse(
        message={"role": "assistant", "content": [{"text": "answer"}]},
        stop_reason="end_turn",
    )
    hooks.after_model_call(
        AfterModelCallEvent(
            agent=agent,
            invocation_state=state,
            stop_response=response,
            invocation_context=invocation_context,
        )
    )
    tool_use = {"toolUseId": "tool-id", "name": "lookup", "input": {"q": "item"}}
    tool_state = {"q": "item"}
    hooks.before_tool_call(
        BeforeToolCallEvent(
            agent=agent,
            selected_tool=None,
            tool_use=tool_use,
            invocation_state=tool_state,
            invocation_context=invocation_context,
        )
    )
    hooks.after_tool_call(
        AfterToolCallEvent(
            agent=agent,
            selected_tool=None,
            tool_use=tool_use,
            invocation_state=tool_state,
            result={"content": [{"text": "found"}]},
            duration=0.25,
            invocation_context=invocation_context,
        )
    )
    hooks.after_invocation(
        AfterInvocationEvent(
            agent=agent,
            invocation_state=state,
            result=SimpleNamespace(stop_reason="end_turn"),
            invocation_context=invocation_context,
        )
    )
    joined = "\n".join(logger.messages)
    assert "AGENT_INVOCATION_START" in joined
    assert "AGENT_INVOCATION_COMPLETE" in joined
    assert "MODEL_REQUEST" in joined and "MODEL_RESPONSE" in joined
    assert "TOOL_REQUEST" in joined and "TOOL_RESPONSE" in joined
    assert f"request_id={request_id}" in joined
    tool_events = [
        line for line in logger.messages if "TOOL_REQUEST" in line or "TOOL_RESPONSE" in line
    ]
    assert all(f"request_id={request_id}" in line for line in tool_events)
    assert "_multi_agent_trace_request_id" not in tool_state
    assert "duration_seconds" in joined
    assert "tool-id" in joined


def test_content_is_omitted_when_disabled() -> None:
    hooks, logger = make_hooks(include_content=False)
    agent = SimpleNamespace(name="demo", system_prompt="hidden system prompt", messages=[])
    state: dict[str, object] = {}
    hooks.before_model_call(BeforeModelCallEvent(agent=agent, invocation_state=state))
    assert "hidden system prompt" not in logger.messages[0]
    assert "[content omitted]" in logger.messages[0]


def test_provider_exception_is_logged_without_configured_secret() -> None:
    hooks, logger = make_hooks()
    agent = SimpleNamespace(name="demo", system_prompt="", messages=[])
    state: dict[str, object] = {}
    hooks.before_model_call(BeforeModelCallEvent(agent=agent, invocation_state=state))
    hooks.after_model_call(
        AfterModelCallEvent(
            agent=agent,
            invocation_state=state,
            exception=RuntimeError("GROQ_API_KEY=test-key"),
        )
    )
    combined = "\n".join(logger.messages)
    assert "'status': 'error'" in combined
    assert "test-key" not in combined
    assert "[REDACTED]" in combined


def test_concurrent_model_calls_keep_their_own_ids_and_durations() -> None:
    hooks, logger = make_hooks()
    agent = SimpleNamespace(name="concurrent", system_prompt="", messages=[])

    def run_one() -> None:
        state: dict[str, object] = {}
        hooks.before_model_call(BeforeModelCallEvent(agent=agent, invocation_state=state))
        hooks.after_model_call(
            AfterModelCallEvent(
                agent=agent,
                invocation_state=state,
                stop_response=AfterModelCallEvent.ModelStopResponse(
                    message={"role": "assistant", "content": []}, stop_reason="end_turn"
                ),
            )
        )

    threads = [threading.Thread(target=run_one) for _ in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    starts = [line for line in logger.messages if "MODEL_REQUEST" in line]
    responses = [line for line in logger.messages if "MODEL_RESPONSE" in line]
    start_ids = {
        re.search(r"'call_id': '([^']+)'", line).group(1)
        for line in starts
        if re.search(r"'call_id': '([^']+)'", line)
    }
    response_ids = {
        re.search(r"'call_id': '([^']+)'", line).group(1)
        for line in responses
        if re.search(r"'call_id': '([^']+)'", line)
    }
    assert len(start_ids) == 12
    assert response_ids == start_ids


def test_trace_logger_uses_rotating_file_handler(tmp_path) -> None:
    settings = Settings.from_env({"AGENT_TRACE_FILE": str(tmp_path / "trace.log")})
    logger = configure_trace_logger(
        settings,
        config=TraceConfig(
            enabled=True,
            file_path=tmp_path / "trace.log",
            include_content=False,
            max_bytes=1234,
            backup_count=2,
        ),
    )
    handler = next(
        handler
        for handler in logger.handlers
        if getattr(handler, "_multi_agent_trace_path", None)
        == str((tmp_path / "trace.log").resolve())
    )
    assert handler.maxBytes == 1234
    assert handler.backupCount == 2
    assert handler.encoding == "utf-8"
    original_handlers = len(logger.handlers)
    configure_trace_logger(
        settings,
        config=TraceConfig(
            enabled=True,
            file_path=tmp_path / "trace.log",
            include_content=False,
            max_bytes=1234,
            backup_count=2,
        ),
    )
    assert len(logger.handlers) == original_handlers
    logger.removeHandler(handler)
    handler.close()


def test_trace_logger_can_be_disabled(tmp_path) -> None:
    settings = Settings.from_env(
        {"AGENT_TRACE_ENABLED": "false", "AGENT_TRACE_FILE": str(tmp_path / "trace.log")}
    )
    logger = configure_trace_logger(settings)
    assert logger.disabled is True
    assert not (tmp_path / "trace.log").exists()


def test_trace_logger_file_setup_failure_uses_stderr(monkeypatch, tmp_path, caplog) -> None:
    def fail(*args, **kwargs):
        raise OSError("permission denied")

    monkeypatch.setattr(
        "multi_agent.observability.logger.logging.handlers.RotatingFileHandler", fail
    )
    settings = Settings.from_env({"AGENT_TRACE_FILE": str(tmp_path / "trace.log")})
    logger = configure_trace_logger(settings)
    handler = next(
        handler
        for handler in logger.handlers
        if getattr(handler, "_multi_agent_trace_path", None)
        == str((tmp_path / "trace.log").resolve())
    )
    assert isinstance(handler, logging.StreamHandler)
    assert "Unable to configure the trace file" in caplog.text
    logger.removeHandler(handler)
    handler.close()


def test_logging_failure_does_not_escape_to_agent_call(caplog) -> None:
    class BrokenLogger:
        def info(self, message: str) -> None:
            raise OSError("disk unavailable")

    hooks, _ = make_hooks()
    hooks.logger = BrokenLogger()
    agent = SimpleNamespace(name="safe", system_prompt="", messages=[])
    with caplog.at_level(logging.WARNING, logger="multi_agent.trace.errors"):
        hooks.before_invocation(BeforeInvocationEvent(agent=agent, invocation_state={}))
    assert "Trace logger failed" in caplog.text
