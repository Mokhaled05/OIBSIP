# Python Task 2 – BMI Calculator

Works out Body Mass Index (BMI) from weight and height and puts the result in a health category. Both tiers are included: a command-line version (Beginner) and a desktop app (Advanced).

## Features

**Beginner – `bmi_cli.py`**
- Asks for weight (kg) and height (m) in the terminal
- BMI = weight / height²
- Categories: Underweight (< 18.5), Normal (18.5–24.9), Overweight (25–29.9), Obese (≥ 30)
- Shows the BMI to 2 decimal places, plus the category
- Rejects empty, non-numeric, zero, negative and unrealistic values with a clear message, then asks again
- Option to calculate again without restarting

**Advanced – `bmi_gui.py`**
- tkinter window: labelled inputs and a Calculate button (Enter also works)
- Colour-coded result: blue = underweight, green = normal, orange = overweight, red = obese
- Several users: type a new name or pick an existing one from the dropdown
- Every result is saved to SQLite (`bmi_records.db`) with a timestamp
- A history table shows the selected user's past records
- "Show Trend" draws a matplotlib line chart of that user's BMI over time, with the category bands shaded behind it
- Database read/write errors appear in a message box instead of crashing the app
- Height can be typed in metres (1.75) or centimetres (175)

## Project files

```
Python-Task2-BMICalculator/
├── bmi_core.py      # formula, categories, validation, SQLite class (shared)
├── bmi_cli.py       # Beginner tier
├── bmi_gui.py       # Advanced tier
├── requirements.txt
└── screenshots/     # add your screenshots here
```

## Running

```bash
pip install -r requirements.txt
python bmi_cli.py    # command-line version
python bmi_gui.py    # GUI version
```

tkinter comes with the standard Python installer on Windows and macOS. On Ubuntu, run `sudo apt install python3-tk`.

## Notes

- Every SQL query uses `?` placeholders, so a user name can't inject SQL.
- The calculation and validation live in one file (`bmi_core.py`), so both versions always give the same answer.
- BMI is a screening number only. It doesn't measure body fat directly.

## Demo video checklist

1. Title card (2 s): full name, Python Programming, Task 2 – BMI Calculator
2. CLI: one valid calculation, then a wrong input ("abc", "-5") showing the error message
3. GUI: add 3–4 records for one user (different weights), showing the colour change
4. Add a second user to show multi-user support
5. Open "Show Trend" to show the graph
