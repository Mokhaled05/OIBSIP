"""
weather_cli.py - Beginner tier: command-line weather app.

Run:  python weather_cli.py
Needs: environment variable OWM_API_KEY (free key from openweathermap.org)
"""

from weather_core import WeatherError, c_to_f, fetch_current


def show(w):
    print("-" * 42)
    print(f"  {w['city']}, {w['country']}")
    print("-" * 42)
    print(f"  Temperature : {w['temp_c']:.1f} °C  /  {c_to_f(w['temp_c']):.1f} °F")
    print(f"  Feels like  : {w['feels_c']:.1f} °C  /  {c_to_f(w['feels_c']):.1f} °F")
    print(f"  Condition   : {w['description']}")
    print(f"  Humidity    : {w['humidity']} %")
    print(f"  Wind speed  : {w['wind_ms']} m/s  ({w['wind_ms'] * 3.6:.1f} km/h)")
    print("-" * 42)


def main():
    print("=" * 42)
    print("              WEATHER APP")
    print("=" * 42)
    print("Type a city (e.g. Cairo or Paris,FR) or a ZIP code (e.g. 10001,us).")
    print("Type 'q' to quit.\n")
    while True:
        place = input("City / ZIP: ").strip()
        if place.lower() in ("q", "quit", "exit"):
            print("Goodbye!")
            break
        if not place:
            print("  Error: the city can't be empty.\n")
            continue
        try:
            show(fetch_current(place))
        except WeatherError as err:
            print(f"  Error: {err}\n")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
