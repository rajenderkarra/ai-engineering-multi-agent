# AI Engineering Multi-Agent

A practical reference project for building multi-agent applications with the
[Strands Agents SDK](https://strandsagents.com/). It refactors four notebook
lessons into shared Python infrastructure and runnable examples. Groq is the
default OpenAI-compatible provider; OpenAI is also supported.

> **Scope:** examples are learning demonstrations, not investment, tutoring,
> fraud, shipping, or payment services. The order workflow simulates shipping
> and refund steps and does not make external business transactions.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Patterns](#the-four-patterns)
- [Install and configure](#installation)
- [Run examples](#run-the-examples)
- [Tests and quality](#tests-and-quality)
- [Logging and privacy](#logging-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Documentation](#documentation)
- [Future enhancements](#future-enhancements)
- [License](#license)

## Features

- Four reusable patterns: supervisor-worker, agent-as-tool, graph and swarm.
- One model factory and one set of Strands lifecycle hooks shared by all agents.
- Groq by default, with configurable OpenAI-compatible base URLs and OpenAI support.
- Market research workers with compact Tavily search and Yahoo Finance tools.
- Optional Alpha Vantage integration that remains disabled until its key is set.
- Explicit graph decision markers with fail-closed routing for missing or invalid values.
- Rotating, correlated trace logs with configurable payload omission and credential redaction.
- Tests use mocks or offline construction; the default unit suite never calls external APIs.

## Technologies

Python 3.11+, Strands Agents SDK, Strands OpenAI-compatible model integration,
Groq, OpenAI, python-dotenv, Tavily, yfinance, Alpha Vantage, pandas, pytest,
pytest-cov and Ruff.

## Architecture

```mermaid
flowchart TD
    Env[".env / environment"] --> Settings["multi_agent.config.Settings"]
    Settings --> Factory["Shared model factory"]
    Factory --> Agents["Example agents"]
    Hooks["Shared AgentTraceHooks"] --> Agents
    Agents --> Patterns["Supervisor / Tool / Graph / Swarm"]
    Patterns --> Tools["Tavily / Yahoo Finance / Alpha Vantage"]
    Hooks --> Logs["Rotating redacted trace log"]
    Patterns --> Logs
```

### Project structure

```text
src/multi_agent/
  agents/              shared agent creation
  common/              application exceptions
  config/              environment-backed settings
  models/              provider-neutral model factory
  observability/       rotating logger, hooks, redaction and trace config
  orchestration/       shared execution logging and fail-closed graph routing
  tools/               web search and financial tools
examples/
  01_supervisor_worker/
  02_agent_as_tool/
  03_graph_pattern/
  04_swarm_pattern/
tests/
  unit/
  integration/         offline build checks (no API calls)
docs/
scripts/
```

See [architecture](docs/architecture.md), [configuration](docs/configuration.md),
[pattern details](docs/multi-agent-patterns.md), and
[logging guidance](docs/logging-and-observability.md).

## The four patterns

| Pattern | Orchestration | Control | Use Case |
|---|---|---|---|
| Supervisor–Worker | Central supervisor | Supervisor | Parallel market research |
| Agent as Tool | Orchestrator delegates | Orchestrator | Specialized tutoring |
| Graph | Explicit conditional edges | Application code | Auditable order workflows |
| Swarm | Agent handoffs | Agents | Iterative game-level design |

**Supervisor–Worker** can combine independent expertise and adapt delegation,
but depends on the supervisor choosing relevant workers and managing context.
**Agent as Tool** is straightforward and keeps the teacher/orchestrator in
control, though the orchestrator remains a serial decision point.
**Graph** makes paths auditable and predictable; it is less flexible when work
does not fit known routes. **Swarm** supports emergent collaboration, but
requires strict iteration and time limits and has less predictable cost.

```mermaid
flowchart LR
  Q[Research question] --> S[Supervisor]
  S --> N[News worker]
  S --> F[Financial worker]
  S --> M[Sentiment worker]
  N --> S
  F --> S
  M --> S
  S --> A[Balanced educational summary]
```

```mermaid
flowchart LR
  Student --> Teacher
  Teacher --> Math[Math tutor]
  Teacher --> Writing[Writing coach]
  Teacher --> Science[Science helper]
  Math --> Teacher
  Writing --> Teacher
  Science --> Teacher
```

```mermaid
flowchart TD
  Risk[Risk analyzer] -->|HIGH_VALUE| Review[Manual review]
  Risk -->|SUSPICIOUS| Fraud[Fraud check]
  Risk -->|LOW_RISK| Inventory[Inventory]
  Review --> Inventory
  Fraud --> Inventory
  Inventory -->|IN_STOCK| Ship[Simulated shipping]
  Inventory -->|OUT_OF_STOCK| Refund[Simulated refund]
```

```mermaid
flowchart LR
  Level[Level designer] <--> Narrative[Narrative designer]
  Level <--> Balance[Difficulty balancer]
  Narrative <--> Balance
  Balance <--> Playtest[Game designer]
  Playtest -->|ready| Done[Final design]
```

### Examples and real-world analogues

1. **Supervisor–Worker — Market research:** recent news, company financials
   and investor sentiment are delegated to specialists and synthesized.
2. **Agent as Tool — Tutoring:** a teacher delegates math, writing and science
   questions to focused tutors while keeping final-answer responsibility.
3. **Graph — Order processing:** risk and inventory decisions select explicit
   review, fraud, simulated-shipping or simulated-refund paths.
4. **Swarm — Game level design:** layout, narrative, balance and playtesting
   agents refine one shared creative task through handoffs.

## Installation

Use Python 3.11 or newer. From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e .
Copy-Item .env.example .env
```

On Linux/macOS, activate with `source .venv/bin/activate`; copy the template
with `cp .env.example .env`.
The editable install makes the `src`-layout package importable when you run
examples from the repository root.

### Provider setup

For **Groq** (default), set `GROQ_API_KEY` in `.env`. The default model is
`openai/gpt-oss-120b`; `GROQ_MODEL_ID` and `GROQ_BASE_URL` can be overridden.
Groq reasoning output is disabled in model parameters to keep the user-facing
response focused.

For **OpenAI**, set `LLM_PROVIDER=openai` and `OPENAI_API_KEY`. The default
model is `gpt-4o-mini`; use `OPENAI_MODEL_ID` and `OPENAI_BASE_URL` to override
provider settings. The selected provider key is validated when the model is
created, not while importing the package.

`TAVILY_API_KEY` enables worker web searches. If it is not configured, the tool
returns an explicit availability message. `ALPHA_VANTAGE_API_KEY` is optional;
without it, financial data uses Yahoo Finance and the optional tool reports that
it is unavailable.

See the complete [environment variable reference](docs/configuration.md).

## Run the examples

From the repository root after activating the environment and configuring a
provider key:

```powershell
python -m examples.01_supervisor_worker.main
python -m examples.02_agent_as_tool.main
python -m examples.03_graph_pattern.main
python -m examples.04_swarm_pattern.main
```

The supervisor example runs the EV question and lists renewable-energy and
semiconductor prompts for quick reuse. The tutoring and graph examples execute
all three notebook scenarios. The swarm runs the abandoned-space-station
stealth mission brief.

## Tests and quality

```powershell
python -m pytest tests/unit -v
python -m pytest tests/integration -v
python -m pytest tests/unit --cov=multi_agent --cov-report=term-missing
ruff check .
ruff format --check .
```

Integration tests only build agents, graph and swarm with a local, non-calling
model configuration. They do not require credentials or contact providers.
The default test commands do not execute external API requests. `make test`,
`make integration`, `make lint` and `make format` are also available where Make
is installed.

## Logging and privacy

All agents share `AgentTraceHooks`. Logs cover invocation, model and tool
lifecycles. Pattern wrappers add only SDK-returned graph paths, graph condition
decisions, supervisor/teacher completion, and swarm `node_history` results.
Entries include timestamps, provider/model, request correlation IDs and
durations when available.

The default destination is
`~/.strands/logs/ai-engineering-multi-agent.log` (Windows: under the user
profile). Rotation defaults to 10 MB with three backups. Override with
`AGENT_TRACE_FILE`.

```text
2026-12-26T18:30:00.123+05:30 | MODEL_REQUEST | agent=financial_agent | provider=groq | model=openai/gpt-oss-120b | request_id=...
2026-12-26T18:30:02.450+05:30 | MODEL_RESPONSE | agent=financial_agent | provider=groq | model=openai/gpt-oss-120b | request_id=... | {'status': 'success', 'duration_seconds': 2.327}
```

`AGENT_TRACE_INCLUDE_CONTENT=true` includes payloads after redaction and is the
learning-notebook-compatible default. Set it to `false` to omit prompts,
responses and tool payloads. Detailed traces may contain confidential business
or user data: keep them private and never commit or share them. Known API keys,
authorization headers, bearer tokens and credential-like values are redacted.
Logging errors fall back to diagnostics and do not interrupt agent execution.

Read [logging and observability](docs/logging-and-observability.md) before
enabling content traces in a sensitive environment.

## Troubleshooting

- **Missing provider key:** set `GROQ_API_KEY` or `OPENAI_API_KEY` for the
  selected `LLM_PROVIDER`. The error identifies the missing variable without
  including its value.
- **Search unavailable:** set `TAVILY_API_KEY`; each worker task is limited to
  two searches with no more than three compact snippets per response.
- **No Alpha Vantage quote:** set `ALPHA_VANTAGE_API_KEY`; Yahoo Finance remains
  the primary, no-key financial source.
- **Groq rate limits or context limits:** use a model with available quota,
  shorten the task, or turn off trace content with
  `AGENT_TRACE_INCLUDE_CONTENT=false`.
- **Graph invalid marker:** decision nodes must end with the exact
  `RISK_CATEGORY: ...` or `STOCK_STATUS: ...` marker; invalid results fail
  rather than route to an unrelated step.
- **PowerShell activation blocked:** use an approved execution policy for the
  current user or invoke the environment's Python executable directly.

## Future enhancements

Potential follow-ups include provider-independent integration tests with an
in-process mock model, persistence and replay of graph/swarm runs, configurable
rate limiting and caching, and additional OpenAI-compatible providers.

## License

This repository includes an MIT license; see [LICENSE](LICENSE).
