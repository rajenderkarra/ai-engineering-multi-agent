# Architecture

## Package boundaries

- `multi_agent.config`: immutable environment-backed settings. Provider
  credentials are excluded from settings representations and validated when
  the model factory is called.
- `multi_agent.models`: one factory creates the Strands OpenAI-compatible
  `OpenAIModel`; examples do not configure providers independently.
- `multi_agent.agents`: constructs named Strands agents with the shared model
  and lifecycle hook provider.
- `multi_agent.tools`: compact Tavily web search and Yahoo Finance / optional
  Alpha Vantage financial functions.
- `multi_agent.observability`: trace configuration, rotating logger,
  credential redaction and SDK hook implementation.
- `multi_agent.orchestration`: common event logging and fail-closed business
  decision parsing for example-level execution.
- `multi_agent.common`: configuration, routing and domain exceptions.
- `examples`: business-specific agent prompts and orchestration. Each example
  owns its responsibilities and uses common infrastructure.

## Dependency direction

```text
config -> common
models -> config
observability -> config, common
agents -> models, config, observability
tools -> config
orchestration -> config, observability
examples -> agents, tools, orchestration, Strands orchestration APIs
```

Examples may depend on shared packages; shared packages do not import concrete
example modules. API integrations are called only from tools at execution time.

## Model and agent creation

`Settings.from_env()` loads `.env` values without overwriting already-defined
environment values. `create_model()` checks only the selected provider key,
selects its configured ID and URL, applies five retries and sets Groq's
`include_reasoning` option. Every example accepts a model parameter for tests
and reuses it among the agents it creates.

`create_agent()` consistently supplies names, prompts, tools, model and shared
hooks. Specialists may be adapted with `Agent.as_tool()` or directly provided
as teacher tools. Graph nodes and swarm nodes are ordinary agents configured
through this same helper.

## Orchestration

- Supervisor–worker wraps workers with `Agent.as_tool()`.
- Agent-as-tool passes specialists directly into the teacher's `tools`.
- Graph uses Strands `GraphBuilder`, fixed node IDs and Python edge conditions.
- Swarm uses Strands `Swarm` with a level-designer entry point and explicit
  handoff limits.

See [multi-agent patterns](multi-agent-patterns.md) for each workflow and its
trade-offs.
