# Python Task 3 – Random Password Generator

Generates strong random passwords from the options you choose. Both tiers are included: a command-line version (Beginner) and a desktop app (Advanced).

## Features

**Beginner – `password_cli.py`**
- Asks for the length (minimum 8 enforced, maximum 128)
- Asks which types to include: uppercase, lowercase, numbers, symbols (at least 2 required)
- Rejects text, too-short lengths and fewer than 2 types, with a clear message
- Generates another password without restarting, with the same or new settings
- Shows a strength rating for every password

**Advanced – `password_gui.py`**
- Slider and spinbox for the length; checkboxes for the character types
- Uses the `secrets` module for cryptographically secure randomness
- Strength bar (red / orange / green) with Weak / Medium / Strong and the entropy in bits
- Every password is guaranteed to contain at least one character from each selected type
- Copies to the clipboard automatically on generation (`pyperclip`, with a tkinter fallback); a Copy button too
- "Exclude ambiguous characters" option removes look-alikes such as 0 O o 1 l I
- History of the last 5 passwords, kept **in memory only**: nothing is written to a file, and it disappears when the app closes. Double-click a history entry to copy it again.

## How it works

1. One random character is picked from each selected type, which gives the guarantee.
2. The remaining characters are picked from all selected types combined.
3. The list is shuffled with `secrets.SystemRandom`, so the guaranteed characters don't always sit at the start.

**Why `secrets` and not `random`?** `random` is a pseudo-random generator built for simulations. Its output can be predicted once its internal state is known. `secrets` uses the operating system's secure random source, which is the right tool for passwords. Both tiers use it.

**Strength:** entropy = length × log2(size of the character pool used). Below 50 bits is Weak, 50–80 is Medium, 80 or more is Strong. For example, 16 characters drawn from all four types is about 103 bits.

## Project files

```
Python-Task3-PasswordGenerator/
├── password_core.py   # generation, validation, strength (shared)
├── password_cli.py    # Beginner tier
├── password_gui.py    # Advanced tier
└── requirements.txt
```

## Running

```bash
pip install -r requirements.txt
python password_cli.py
python password_gui.py
```

## Demo video checklist

1. Title card (2 s): full name, Python Programming, Task 3 – Random Password Generator
2. CLI: a wrong length (e.g. 4), then fewer than 2 types (error), then a valid password, then "generate another"
3. GUI: move the slider, untick some types, tick "exclude ambiguous", watch the strength bar change
4. Paste into Notepad to prove the clipboard copy works
5. Show the history list filling up to 5 entries
