"""Run all three tutoring examples."""

from .teacher import answer_student


def main() -> None:
    questions = (
        "Can you help me solve this quadratic equation: x^2 + 5x + 6 = 0?",
        #"How do I write a strong thesis statement for my essay about climate change?",
        #"Why does ice float on water?",
    )
    for question in questions:
        print(f"\nStudent: {question}")
        print("Teacher:", answer_student(question))


if __name__ == "__main__":
    main()
