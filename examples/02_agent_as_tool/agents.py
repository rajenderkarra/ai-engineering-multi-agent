"""Specialist tutors for the teacher orchestration pattern."""

from strands import Agent
from strands.models.model import Model

from multi_agent.agents.base import create_agent, resolve_model
from multi_agent.config.settings import Settings
from multi_agent.observability.agent_hooks import AgentTraceHooks

TEACHER_PROMPT = """You are a friendly teacher who helps students by delegating to specialist tutors.
Never solve problems yourself. Always delegate math problems to math_tutor, writing questions to writing_coach,
and science questions to science_helper. After the specialist responds, present the answer clearly and kindly."""


def build_agents(
    *,
    model: Model | str | None = None,
    settings: Settings | None = None,
    trace_hooks: AgentTraceHooks | None = None,
) -> tuple[Agent, Agent, Agent, Agent]:
    """Build math, writing and science specialists and the teacher."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    math_tutor = create_agent(
        name="math_tutor",
        description="Solves mathematical equations and explains math concepts step by step.",
        system_prompt="You are a math tutor. Solve math problems and explain solutions clearly, step by step.",
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    writing_coach = create_agent(
        name="writing_coach",
        description="Helps with writing, grammar and essay structure.",
        system_prompt="You are a writing coach. Give constructive help with grammar, writing and essay structure.",
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    science_helper = create_agent(
        name="science_helper",
        description="Explains scientific concepts in simple language with real-world examples.",
        system_prompt="You are a science tutor. Explain scientific concepts simply and use real-world examples.",
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    teacher = create_agent(
        name="teacher",
        system_prompt=TEACHER_PROMPT,
        tools=[math_tutor, writing_coach, science_helper],
        model=model,
        settings=settings,
        trace_hooks=trace_hooks,
    )
    return math_tutor, writing_coach, science_helper, teacher
