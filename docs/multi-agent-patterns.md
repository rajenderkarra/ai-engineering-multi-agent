# Multi-agent patterns

## Supervisor–Worker

The market-research supervisor delegates to news, financial and sentiment
workers using `Agent.as_tool()`, then synthesizes their reports. Broad questions
receive sensible defaults instead of repeated clarification requests. This is
useful when expertise can be split into complementary research tasks. The
supervisor is flexible but incurs additional model calls and must reconcile
potentially conflicting reports.

## Agent as Tool

The tutoring teacher is the orchestrator. It passes math, writing and science
specialists directly as tools, chooses an appropriate expert and presents the
response. This is a simple delegation model with explicit central control.
The teacher must correctly route the question, and requests remain dependent on
the teacher's tool selection.

## Graph

Order processing has explicit edges:

```text
risk_analysis
  HIGH_VALUE -> manual_review -> inventory_check
  SUSPICIOUS -> fraud_check -> inventory_check
  LOW_RISK ------------------> inventory_check
inventory_check
  IN_STOCK -> shipping (simulated)
  OUT_OF_STOCK -> refund (simulated)
```

Routing reads only the final `RISK_CATEGORY` or `STOCK_STATUS` marker. Missing,
unreadable or invalid values raise a routing error so execution fails closed;
they never silently route to an unrelated business step. The workflow is
predictable and auditable, but is less suitable for unknown, evolving paths.
Shipping and refund agents are explanatory demonstrations only.

## Swarm

The level designer starts a shared-context collaboration with narrative,
difficulty and gameplay specialists. Agents can hand off to each other as work
evolves; the path comes from the actual Strands `node_history`. Handoff,
iteration, timeout and repeated-agent limits bound execution. This suits
creative iteration; its path and token consumption are less predictable than a
graph.

## Comparison and selection

| Pattern | Orchestration | Control | Choose when |
|---|---|---|---|
| Supervisor–Worker | Central supervisor | Supervisor | Parallel research needs final synthesis |
| Agent as Tool | Orchestrator calls experts | Orchestrator | A focused task needs one or more known specialists |
| Graph | Explicit conditional edges | Application code | Workflow steps must be fixed, visible and auditable |
| Swarm | Peer agent handoffs | Agents | Creative work benefits from iterative feedback |

Use a graph for compliance-sensitive decisions with known routes; use a swarm
when the route cannot be known in advance. Use supervisor-worker for
independent subtasks, and agent-as-tool when delegation should stay simple and
centralized.
