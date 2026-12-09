"""
password_cli.py - Beginner tier: command-line random password generator.

Run:  python password_cli.py
"""

from password_core import CHARSETS, MIN_LENGTH, generate_password, strength, validate


def ask_length():
    while True:
        raw = input(f"Password length (minimum {MIN_LENGTH}): ").strip()
        if not raw.isdigit():
            print("  Error: please type a whole number, e.g. 16.")
            continue
        try:
            validate(int(raw), ["uppercase", "lowercase"])  # check length only
            return int(raw)
        except ValueError as err:
            print(f"  Error: {err}")


def ask_types():
    while True:
        selected = []
        print("Which character types should be included? (y/n)")
        for name in CHARSETS:
            if input(f"  Include {name}? ").strip().lower() in ("y", "yes"):
                selected.append(name)
        if len(selected) >= 2:
            return selected
        print("  Error: choose at least 2 character types.\n")


def main():
    print("=" * 40)
    print("      RANDOM PASSWORD GENERATOR")
    print("=" * 40)
    length = ask_length()
    selected = ask_types()
    while True:
        password = generate_password(length, selected)
        label, _, bits = strength(password)
        print(f"\nYour password: {password}")
        print(f"Strength: {label} ({bits} bits of entropy)\n")
        choice = input("Generate another? (y = same settings / c = change settings / n = quit): ").strip().lower()
        if choice == "c":
            length = ask_length()
            selected = ask_types()
        elif choice != "y":
            print("Goodbye! Keep your passwords safe.")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
