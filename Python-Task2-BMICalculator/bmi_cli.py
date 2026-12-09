"""
bmi_cli.py - Beginner tier: command-line BMI calculator.

Run:  python bmi_cli.py
"""

from bmi_core import calculate_bmi, classify, parse_height, parse_weight


def ask(prompt, parser):
    """Keep asking until the user gives a valid value."""
    while True:
        try:
            return parser(input(prompt))
        except ValueError as err:
            print(f"  Error: {err}")


def main():
    print("=" * 40)
    print("          BMI CALCULATOR")
    print("=" * 40)
    while True:
        weight = ask("Enter your weight in kg: ", parse_weight)
        height = ask("Enter your height in metres (e.g. 1.75): ", parse_height)

        bmi = calculate_bmi(weight, height)
        category, _ = classify(bmi)

        print("-" * 40)
        print(f"  Your BMI : {bmi:.2f}")
        print(f"  Category : {category}")
        print("-" * 40)
        print("  Underweight < 18.5 | Normal 18.5-24.9")
        print("  Overweight 25-29.9 | Obese >= 30")
        print()

        again = input("Calculate again? (y/n): ").strip().lower()
        if again != "y":
            print("Goodbye!")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
