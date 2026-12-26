"""Game design specialists for the agent swarm."""

from strands import Agent
from strands.models.model import Model

from multi_agent.agents.base import create_agent, resolve_model
from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks


def build_agents(
    *,
    model: Model | str | None = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
) -> tuple[Agent, Agent, Agent, Agent]:
    """Build the layout, playtest, narrative and difficulty specialists."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    shared = {"model": model, "settings": settings, "trace_hooks": trace_hooks}
    level_designer = create_agent(
        name="level_designer",
        system_prompt="""You are a Level Designer in a game design swarm. Create level layouts, environments and
visual elements only; do not write narrative or tune difficulty. After your layout, hand off to narrative_designer
for story elements and difficulty_balancer for gameplay tuning. Revise your design when you receive feedback.""",
        **shared,
    )
    game_designer = create_agent(
        name="game_designer",
        system_prompt="""You are a Game Designer in a game design swarm. Playtest designs for fun, usability and
player confusion only; do not redesign layouts or write narrative. Hand off issues to the right specialist. When
ready, provide the final summary and do not hand off.""",
        **shared,
    )
    narrative_designer = create_agent(
        name="narrative_designer",
        system_prompt="""You are a Narrative Designer in a game design swarm. Create story elements, character
backstories and atmosphere only. Do not redesign layouts or adjust difficulty. Hand off to difficulty_balancer
for balance review or game_designer for playtesting feedback.""",
        **shared,
    )
    difficulty_balancer = create_agent(
        name="difficulty_balancer",
        system_prompt="""You are a Difficulty Balancer in a game design swarm. Evaluate progression, enemy
placement and pacing only. Do not redesign layouts or write narrative. Hand off layout or narrative issues to the
appropriate specialist, then hand off to game_designer for a final playtest review.""",
        **shared,
    )
    return level_designer, game_designer, narrative_designer, difficulty_balancer
