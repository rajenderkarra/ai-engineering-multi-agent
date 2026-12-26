"""Shared Strands hooks for invocation, model and tool tracing."""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
from typing import Any
from uuid import uuid4

from strands.hooks import (
    AfterInvocationEvent,
    AfterModelCallEvent,
    AfterToolCallEvent,
    BeforeInvocationEvent,
    BeforeModelCallEvent,
    BeforeToolCallEvent,
    HookProvider,
    HookRegistry,
)

from multi_agent.config.settings import Settings
from multi_agent.observability.logger import configure_trace_logger, emit_trace
from multi_agent.observability.redaction import redact
from multi_agent.observability.trace_config import TraceConfig

_REQUEST_ID_KEY = "_multi_agent_trace_request_id"


class AgentTraceHooks(HookProvider):
    """Thread-safe, privacy-aware tracing for every Strands agent."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        logger: logging.Logger | None = None,
    ) -> None:
        self.settings = settings or Settings.from_env()
        self.config = TraceConfig.from_settings(self.settings)
        self.logger = logger or configure_trace_logger(self.settings, config=self.config)
        self._secrets = tuple(
            secret
            for secret in (
                self.settings.groq_api_key,
                self.settings.openai_api_key,
                self.settings.tavily_api_key,
                self.settings.alpha_vantage_api_key,
            )
            if secret
        )
        self._lock = threading.RLock()
        self._invocations: dict[tuple[str, int], deque[tuple[float, str]]] = defaultdict(deque)
        self._model_calls: dict[tuple[str, int], deque[tuple[float, str]]] = defaultdict(deque)
        self._context_request_ids: dict[tuple[int, int], str] = {}
        self._tool_request_ids: dict[str, str] = {}

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        """Register callbacks for Strands' supported lifecycle events."""
        registry.add_callback(BeforeInvocationEvent, self.before_invocation)
        registry.add_callback(AfterInvocationEvent, self.after_invocation)
        registry.add_callback(BeforeModelCallEvent, self.before_model_call)
        registry.add_callback(AfterModelCallEvent, self.after_model_call)
        registry.add_callback(BeforeToolCallEvent, self.before_tool_call)
        registry.add_callback(AfterToolCallEvent, self.after_tool_call)

    def before_invocation(self, event: BeforeInvocationEvent) -> None:
        request_id = self._ensure_request_id(
            event.invocation_state, event.agent, event.invocation_context
        )
        key = (request_id, id(event.agent))
        with self._lock:
            self._invocations[key].append((time.perf_counter(), request_id))
        self._emit(
            "AGENT_INVOCATION_START",
            event.agent,
            request_id=request_id,
            messages=self._payload(event.messages),
        )

    def after_invocation(self, event: AfterInvocationEvent) -> None:
        request_id = self._ensure_request_id(
            event.invocation_state, event.agent, event.invocation_context
        )
        key = (request_id, id(event.agent))
        with self._lock:
            starts = self._invocations.get(key)
            started = starts.popleft() if starts else None
            if starts is not None and not starts:
                del self._invocations[key]
            if event.invocation_context is not None:
                context_key = (id(event.invocation_context), id(event.agent))
                self._context_request_ids.pop(context_key, None)
        self._emit(
            "AGENT_INVOCATION_COMPLETE",
            event.agent,
            request_id=request_id,
            duration_seconds=round(time.perf_counter() - started[0], 3) if started else None,
            status="completed" if event.result is not None else "result_unavailable",
            stop_reason=getattr(event.result, "stop_reason", None),
        )

    def before_model_call(self, event: BeforeModelCallEvent) -> None:
        request_id = self._ensure_request_id(
            event.invocation_state, event.agent, event.invocation_context
        )
        call_id = uuid4().hex
        key = (request_id, id(event.agent))
        with self._lock:
            self._model_calls[key].append((time.perf_counter(), call_id))
        self._emit(
            "MODEL_REQUEST",
            event.agent,
            request_id=request_id,
            call_id=call_id,
            projected_input_tokens=event.projected_input_tokens,
            system_prompt=self._payload(getattr(event.agent, "system_prompt", None)),
            messages=self._payload(getattr(event.agent, "messages", None)),
        )

    def after_model_call(self, event: AfterModelCallEvent) -> None:
        request_id = self._ensure_request_id(
            event.invocation_state, event.agent, event.invocation_context
        )
        key = (request_id, id(event.agent))
        with self._lock:
            starts = self._model_calls.get(key)
            started = starts.popleft() if starts else None
            if starts is not None and not starts:
                del self._model_calls[key]
        response = event.stop_response
        self._emit(
            "MODEL_RESPONSE",
            event.agent,
            request_id=request_id,
            call_id=started[1] if started else None,
            duration_seconds=round(time.perf_counter() - started[0], 3) if started else None,
            status="error" if event.exception else "success",
            attempt=event.attempt_count,
            stop_reason=response.stop_reason if response else None,
            response=self._payload(response.message if response else None),
            error_type=type(event.exception).__name__ if event.exception else None,
            error=self._redact(str(event.exception)) if event.exception else None,
        )

    def before_tool_call(self, event: BeforeToolCallEvent) -> None:
        tool_use = event.tool_use
        call_id = str(tool_use.get("toolUseId") or uuid4().hex)
        request_id = self._request_id_for_tool(event, call_id)
        self._emit(
            "TOOL_REQUEST",
            event.agent,
            request_id=request_id,
            call_id=call_id,
            tool=tool_use.get("name", "unknown"),
            arguments=self._payload(tool_use.get("input", {})),
        )

    def after_tool_call(self, event: AfterToolCallEvent) -> None:
        tool_use = event.tool_use
        call_id = str(tool_use.get("toolUseId") or "")
        with self._lock:
            request_id = self._tool_request_ids.pop(call_id, None)
            if request_id is None and event.invocation_context is not None:
                context_key = (id(event.invocation_context), id(event.agent))
                request_id = self._context_request_ids.get(context_key)
        request_id = request_id or uuid4().hex
        self._emit(
            "TOOL_RESPONSE",
            event.agent,
            request_id=request_id,
            call_id=call_id or None,
            tool=tool_use.get("name", "unknown"),
            duration_seconds=event.duration,
            status="error" if event.exception else "success",
            result=self._payload(event.result),
            error_type=type(event.exception).__name__ if event.exception else None,
            error=self._redact(str(event.exception)) if event.exception else None,
        )

    def _ensure_request_id(
        self,
        state: dict[str, Any],
        agent: Any,
        invocation_context: Any,
    ) -> str:
        request_id = state.get(_REQUEST_ID_KEY)
        context_key = (
            (id(invocation_context), id(agent)) if invocation_context is not None else None
        )
        if not request_id and context_key is not None:
            with self._lock:
                request_id = self._context_request_ids.get(context_key)
        if not request_id:
            request_id = uuid4().hex
            state[_REQUEST_ID_KEY] = request_id
        if context_key is not None:
            with self._lock:
                self._context_request_ids[context_key] = str(request_id)
        return str(request_id)

    def _request_id_for_tool(self, event: Any, call_id: str) -> str:
        context = event.invocation_context
        context_key = (id(context), id(event.agent)) if context is not None else None
        with self._lock:
            request_id = (
                self._context_request_ids.get(context_key) if context_key is not None else None
            )
            request_id = request_id or uuid4().hex
            self._tool_request_ids[call_id] = request_id
        return request_id

    def _payload(self, value: Any) -> Any:
        if not self.config.include_content:
            return "[content omitted]"
        return self._redact(value)

    def _redact(self, value: Any) -> Any:
        return redact(value, self._secrets)

    def _emit(self, event_name: str, agent: Any, **fields: Any) -> None:
        emit_trace(
            self.logger,
            event_name,
            agent=getattr(agent, "name", "unknown"),
            provider=self.settings.llm_provider,
            model_id=self.settings.model_id,
            request_id=fields.pop("request_id", None),
            include_content=self.config.include_content,
            **fields,
        )
