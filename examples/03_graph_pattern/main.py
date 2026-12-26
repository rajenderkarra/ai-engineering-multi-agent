"""Run the three order-processing route demonstrations."""

from .graph import build_graph, run_order


def main() -> None:
    scenarios = (
        (
            "High-value laptop",
            "Order #12345: $1,500 laptop from an existing customer with 3 previous orders; "
            "billing and shipping address match.",
        ),
        (
            "Low-risk book",
            "Order #67890: $45 book from a returning customer with 50+ previous orders.",
        ),
        (
            "Suspicious limited-edition order",
            "Order #11111: $800 limited edition headphones, account created 5 minutes ago, "
            "shipping to a different country than the billing address.",
        ),
    )
    graph = build_graph()
    for label, task in scenarios:
        result = run_order(graph, task)
        path = " -> ".join(node.node_id for node in result.execution_order)
        print(f"\n{label}\nStatus: {result.status}\nPath: {path}")
        if result.execution_order:
            last_node = result.execution_order[-1].node_id
            print("Final step (simulation):")
            print(result.results[last_node].result)
        print("Shipping/refund steps are demonstrations; no external transaction is performed.")


if __name__ == "__main__":
    main()
