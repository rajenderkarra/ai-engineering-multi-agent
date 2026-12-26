"""Build each orchestration with a local, non-calling OpenAI-compatible client."""

from importlib import import_module

from strands.models.openai import OpenAIModel

from multi_agent.config.settings import Settings

build_research = import_module("examples.01_supervisor_worker.agents").build_agents
build_tutoring = import_module("examples.02_agent_as_tool.agents").build_agents
build_graph = import_module("examples.03_graph_pattern.graph").build_graph
swarm_module = import_module("examples.04_swarm_pattern.swarm")
SwarmOptions = swarm_module.SwarmOptions
build_swarm = swarm_module.build_swarm


def offline_model() -> OpenAIModel:
    return OpenAIModel(
        client_args={"api_key": "not-a-real-key", "base_url": "https://example.invalid/v1"},
        model_id="local-test-model",
    )


def test_supervisor_and_teacher_build_without_credentials() -> None:
    settings = Settings.from_env({"AGENT_TRACE_ENABLED": "false"})
    research = build_research(model=offline_model(), settings=settings)
    tutoring = build_tutoring(model=offline_model(), settings=settings)
    assert [agent.name for agent in research] == [
        "news_agent",
        "financial_agent",
        "sentiment_agent",
        "research_supervisor",
    ]
    assert [agent.name for agent in tutoring] == [
        "math_tutor",
        "writing_coach",
        "science_helper",
        "teacher",
    ]
    assert all(agent.model is research[0].model for agent in research)
    assert all(agent.model is tutoring[0].model for agent in tutoring)


def test_graph_and_swarm_use_expected_nodes_and_safety_limits() -> None:
    settings = Settings.from_env({"AGENT_TRACE_ENABLED": "false"})
    graph = build_graph(model=offline_model(), settings=settings)
    swarm, agents = build_swarm(
        model=offline_model(),
        settings=settings,
        options=SwarmOptions(),
    )
    assert set(graph.nodes) == {
        "risk_analysis",
        "manual_review",
        "fraud_check",
        "inventory_check",
        "shipping",
        "refund",
    }
    assert [agent.name for agent in agents] == [
        "level_designer",
        "game_designer",
        "narrative_designer",
        "difficulty_balancer",
    ]
    assert all(agent.model is agents[0].model for agent in agents)
    assert swarm.entry_point.name == "level_designer"
