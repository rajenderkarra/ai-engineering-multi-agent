"""Compact Tavily search tool with per-task request limits."""

from __future__ import annotations

from typing import Any, Literal

from strands import ToolContext, tool
from strands_tools.tavily import tavily_search

from multi_agent.config.settings import Settings

TimeRange = Literal["day", "week", "month", "year"]
_MAX_SEARCHES_PER_TASK = 2
_MAX_RESULTS = 3
_MAX_SNIPPET_LENGTH = 700


def _format_search_results(response: dict[str, Any]) -> str:
    """Keep the search response small enough for follow-up model requests."""
    results = response.get("results", [])
    if not results:
        answer = response.get("answer")
        return str(answer) if answer else "No web search results were returned."

    formatted: list[str] = []
    for index, result in enumerate(results[:_MAX_RESULTS], start=1):
        title = str(result.get("title") or "Untitled")
        url = str(result.get("url") or "")
        snippet = str(result.get("content") or result.get("snippet") or "")
        if len(snippet) > _MAX_SNIPPET_LENGTH:
            snippet = snippet[:_MAX_SNIPPET_LENGTH].rstrip() + "..."
        formatted.append(f"{index}. {title}\n{url}\n{snippet}".strip())
    return "\n\n".join(formatted)


async def _search_web(
    query: str,
    *,
    time_range: TimeRange = "month",
    settings: Settings | None = None,
    search_callable: Any = tavily_search,
) -> str:
    """Search Tavily and return no more than three compact result snippets."""
    settings = settings or Settings.from_env()
    if not settings.tavily_api_key:
        return "TAVILY_API_KEY is not configured; web search is unavailable."
    try:
        response = await search_callable(
            query=query,
            max_results=_MAX_RESULTS,
            time_range=time_range,
        )
    except Exception as exc:
        return f"Web search failed ({type(exc).__name__}); try again later."
    if not isinstance(response, dict):
        return "Web search returned an unsupported response."
    return _format_search_results(response)


@tool(context=True)
async def web_search(
    query: str,
    tool_context: ToolContext,
    time_range: TimeRange = "month",
) -> str:
    """Search the web, returning up to three recent snippets.

    Args:
        query: What to search for.
        time_range: Recency window: day, week, month or year.
    """
    state = tool_context.agent.state
    searches = state.get("searches") or 0
    if searches >= _MAX_SEARCHES_PER_TASK:
        return "Search limit reached; answer using the results already collected."
    state.set("searches", searches + 1)
    return await _search_web(query, time_range=time_range)
