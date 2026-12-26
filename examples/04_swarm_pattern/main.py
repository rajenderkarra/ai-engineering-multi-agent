"""Run the stealth-level design collaboration."""

from .swarm import run_design


def main() -> None:
    task = (
        "Design a stealth mission level in an abandoned space station.\n"
        "The level needs to support multiple playstyles (aggressive stealth, patient stealth, "
        "and ghost runs).\n"
        "Include at least 3 distinct zones with different difficulty levels,\n"
        "narrative elements that explain why the station was abandoned,\n"
        "and ensure the difficulty curve is appropriate for mid-game players."
    )
    result = run_design(task)
    print("=" * 80)
    print("HANDOFF CHAIN:")
    for node in result.node_history:
        print(f"  -> {node.node_id}")
    print(
        f"\nStatus: {result.status} | iterations: {result.execution_count} "
        f"| time: {result.execution_time / 1000:.1f}s"
    )
    if result.node_history:
        last_node = result.node_history[-1].node_id
        print("\nFinal result:")
        print(result.results[last_node].result)


if __name__ == "__main__":
    main()
