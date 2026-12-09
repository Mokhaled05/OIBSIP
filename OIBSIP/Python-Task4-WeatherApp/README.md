# Python Task 4 – Basic Weather App

Fetches live weather for any city or ZIP code. Both tiers are included: a command-line version (Beginner) and a desktop app with forecasts and icons (Advanced).

## Features

**Beginner – `weather_cli.py`**
- Asks for a city name (`Cairo`, `Paris,FR`) or ZIP code (`10001`, `10001,us`)
- Calls the OpenWeatherMap API and reads the JSON response
- Shows the temperature in °C and °F, "feels like", humidity, condition and wind speed
- Clear messages for: empty input, city not found, network down or timeout, invalid API key, rate limit

**Advanced – `weather_gui.py`**
- tkinter window with a city box, a "Get Weather" button (Enter also works) and a results panel
- Weather icons from OpenWeatherMap's icon URLs, loaded with Pillow
- Next 6 hours: true hourly forecast
- Next 5 days: high/low and the most common condition for each day
- °C / °F toggle button (converts instantly, no new request)
- Bonus: "📍 My location" detects your city from your IP address with ipinfo.io
- Every error appears inside the window, not in the terminal
- Network calls run in a background thread, so the window never freezes

## APIs used

| API | Used for | Key needed? |
|---|---|---|
| OpenWeatherMap `/weather` | current conditions | yes (free) |
| OpenWeatherMap `/forecast` | 5-day forecast (grouped from 3-hour steps) | yes (same key) |
| Open-Meteo `/forecast` | next 6 hours, one hour at a time | no |
| ipinfo.io | approximate location (bonus) | no |

OpenWeatherMap's free plan only has 3-hour forecast steps. Its hourly data needs a paid plan. So the hourly panel uses Open-Meteo, a free equivalent API, as the task allows. Open-Meteo's weather codes are mapped to OpenWeatherMap's icons, so every icon matches.

## Setup

1. Sign up at https://openweathermap.org and copy your API key. A new key can take up to 2 hours to activate.
2. Set it as an environment variable. Never paste the key into the code or push it to GitHub.

```bash
# Windows (PowerShell)
$env:OWM_API_KEY = "your_key_here"
# macOS / Linux
export OWM_API_KEY="your_key_here"
```

3. Install the packages and run:

```bash
pip install -r requirements.txt
python weather_cli.py
python weather_gui.py
```

## Project files

```
Python-Task4-WeatherApp/
├── weather_core.py   # API calls, input checks, JSON parsing, error messages (shared)
├── weather_cli.py    # Beginner tier
├── weather_gui.py    # Advanced tier
└── requirements.txt
```

## Demo video checklist

1. Title card (2 s): full name, Python Programming, Task 4 – Basic Weather App
2. CLI: one city, one ZIP code, one fake city ("Xyzabc", showing the error), and an empty input
3. GUI: search a city, show the icons and both forecast rows, toggle °C/°F
4. Click "📍 My location"
5. Search a wrong city to show the in-window error
