"""Run the supervisor-worker market research demonstration."""

from .supervisor import run_research


def main() -> None:
    questions = (
        "Should I invest in electric vehicle companies?",
        #"What's the outlook for renewable energy stocks?",
        #"Analyze the semiconductor industry.",
    )
    print("Question:", questions[0], "\n")
    print(run_research(questions[0]))
    print("\nOther example questions:")
    for question in questions[1:]:
        print(f"- {question}")


if __name__ == "__main__":
    main()
