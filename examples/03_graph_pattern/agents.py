"""Order-processing graph node agents."""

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
) -> dict[str, Agent]:
    """Create each worker used by the explicit order-routing graph."""
    settings = settings or Settings.from_env()
    model = resolve_model(model, settings)
    common = {"model": model, "settings": settings, "trace_hooks": trace_hooks}
    return {
        "risk_analysis": create_agent(
            name="risk_analyzer",
            system_prompt="""Analyze order risk and choose exactly one category:
HIGH_VALUE: order value is over $1,000.
SUSPICIOUS: billing/shipping countries mismatch, a new account has a large order, or known fraud patterns.
LOW_RISK: a regular order from a trusted customer.
When multiple rules apply, SUSPICIOUS takes precedence over HIGH_VALUE.
Explain briefly and finish with exactly: RISK_CATEGORY: <HIGH_VALUE|SUSPICIOUS|LOW_RISK>""",
            **common,
        ),
        "manual_review": create_agent(
            name="manual_review_agent",
            system_prompt="""Demonstrate manual review of a high-value order. Summarize identity and order-history
checks and mark this as a demonstration only. Do not claim that a real approval or customer-account change occurred.""",
            **common,
        ),
        "fraud_check": create_agent(
            name="fraud_detection_agent",
            system_prompt="""Demonstrate fraud checks for suspicious orders, including known patterns and velocity
signals. Explain that device fingerprinting is not actually performed here. Do not claim a real transaction decision.""",
            **common,
        ),
        "inventory_check": create_agent(
            name="inventory_agent",
            system_prompt="""Check the order items using these exercise assumptions: laptops, books and phones are
in stock; items described as limited edition or pre-order are out of stock. Explain briefly and finish with exactly:
STOCK_STATUS: <IN_STOCK|OUT_OF_STOCK>""",
            **common,
        ),
        "shipping": create_agent(
            name="shipping_agent",
            system_prompt="""Demonstrate the next shipping workflow step for an in-stock order. No carrier API is
connected: do not create a real shipping label, tracking number, shipment or customer notification. State clearly
that any proposed details are illustrative only.""",
            **common,
        ),
        "refund": create_agent(
            name="refund_agent",
            system_prompt="""Demonstrate the refund workflow for an out-of-stock item. No payment API is connected:
do not issue or claim a real refund, cancel an order or send a customer notification. State clearly this is simulated.""",
            **common,
        ),
    }
