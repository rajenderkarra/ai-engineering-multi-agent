"""Tavily tool behavior without external API calls."""

import asyncio
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch

from multi_agent.config.settings import Settings
from multi_agent.tools.web_search import _format_search_results, _search_web


def test_formats_no_more_than_three_compact_results() -> None:
    results = [
        {"title": str(index), "url": "https://example.test", "content": "x" * 1000}
        for index in range(5)
    ]
    formatted = _format_search_results({"results": results})
    assert formatted.count("https://example.test") == 3
    assert len(formatted) < 2300


def test_missing_key_and_search_failures_are_clear() -> None:
    missing_key = Settings.from_env({})
    result = asyncio.run(_search_web("query", settings=missing_key))
    assert "TAVILY_API_KEY is not configured" in result

    async def fail(**kwargs):
        raise TimeoutError("credential-containing details should not escape")

    configured = Settings.from_env({"TAVILY_API_KEY": "test"})
    failed = asyncio.run(_search_web("query", settings=configured, search_callable=fail))
    assert "Web search failed (TimeoutError)" in failed


def test_search_passes_recency_and_limits_to_provider() -> None:
    calls = []

    async def search(**kwargs):
        calls.append(kwargs)
        return {
            "results": [{"title": "headline", "url": "https://example.test", "content": "snippet"}]
        }

    settings = Settings.from_env({"TAVILY_API_KEY": "test"})
    result = asyncio.run(
        _search_web("latest topic", time_range="week", settings=settings, search_callable=search)
    )
    assert calls == [{"query": "latest topic", "max_results": 3, "time_range": "week"}]
    assert "headline" in result


def test_search_wrapper_enforces_two_searches_per_task() -> None:
    module = import_module("multi_agent.tools.web_search")
    calls = []

    async def search(query, *, time_range="month"):
        calls.append(query)
        return "compact results"

    class AgentState:
        def __init__(self) -> None:
            self.values = {}

        def get(self, key):
            return self.values.get(key)

        def set(self, key, value):
            self.values[key] = value

    context = SimpleNamespace(agent=SimpleNamespace(state=AgentState()))
    with patch.object(module, "_search_web", search):
        first = asyncio.run(module.web_search.__wrapped__("one", context))
        second = asyncio.run(module.web_search.__wrapped__("two", context))
        third = asyncio.run(module.web_search.__wrapped__("three", context))
    assert first == second == "compact results"
    assert "Search limit reached" in third
    assert calls == ["one", "two"]
