"""Market research specialist and supervisor agents."""

from strands import Agent
from strands.models.model import Model

from multi_agent.agents.base import create_agent, resolve_model
from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks
from multi_agent.tools.financial_tools import financial_toolset
from multi_agent.tools.web_search import web_search

NEWS_PROMPT = """You are a news research specialist. Research recent company and industry developments.
Focus on recent news using a week or month time range, prefer reliable sources, and summarize facts, dates and trends.
Make at most two web_search calls; each worker task is limited to two compact searches."""

FINANCIAL_PROMPT = """You are a financial analysis specialist. Analyze financial metrics, stock performance and valuations.
Use the stock price, history and financial metrics tools; compare no more than three companies.
Use web_search at most once and distinguish reported facts from analysis."""

SENTIMENT_PROMPT = """You are a market sentiment analyst. Research investor discussions and commentary.
Identify both bullish and bearish opinions, common concerns and excitement, and retail versus institutional signals.
Summarize the overall mood without treating sentiment as a prediction. Make at most two web_search calls."""

SUPERVISOR_PROMPT = """You are a market research coordinator. Understand each question, delegate relevant research to
news_agent, financial_agent and sentiment_agent, then synthesize a balanced response. Choose sensible defaults
(such as leading companies in a broad sector question) and delegate directly instead of asking the user to narrow
the question. This is educational analysis, not personalized investment advice; say so briefly in the final response."""


def build_agents(
    *,
    model: Model | str | None = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
) -> tuple[Agent, Agent, Agent, Agent]:
    """Build the three research workers and their coordinating supervisor."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    news_agent = create_agent(
        name="news_agent",
        description="Researches recent news and developments about companies and industries.",
        system_prompt=NEWS_PROMPT,
        tools=[web_search],
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    financial_agent = create_agent(
        name="financial_agent",
        description="Analyzes stock prices, historical performance and company financial metrics.",
        system_prompt=FINANCIAL_PROMPT,
        tools=financial_toolset() + [web_search],
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    sentiment_agent = create_agent(
        name="sentiment_agent",
        description="Analyzes market sentiment and investor commentary.",
        system_prompt=SENTIMENT_PROMPT,
        tools=[web_search],
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    supervisor = create_agent(
        name="research_supervisor",
        system_prompt=SUPERVISOR_PROMPT,
        tools=[
            news_agent.as_tool(),
            financial_agent.as_tool(),
            sentiment_agent.as_tool(),
        ],
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    return news_agent, financial_agent, sentiment_agent, supervisor
