"""
weather_core.py - API calls and data parsing shared by the CLI and GUI.

Data sources (all free):
- OpenWeatherMap  : current weather + 5-day forecast  (needs a free API key)
- Open-Meteo      : true hourly forecast for the next 6 hours (no key needed;
                    OpenWeatherMap's free plan only has 3-hour steps)
- ipinfo.io       : approximate location from your IP address (bonus)
"""

import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

import requests

OWM_URL = "https://api.openweathermap.org/data/2.5"
ICON_URL = "https://openweathermap.org/img/wn/{code}@2x.png"
TIMEOUT = 8


class WeatherError(Exception):
    """Error with a message that is safe to show to the user."""


def get_api_key():
    key = os.getenv("OWM_API_KEY", "").strip()
    if not key:
        raise WeatherError(
            "No API key found. Get a free key at openweathermap.org and set the "
            "OWM_API_KEY environment variable."
        )
    return key


def c_to_f(c):
    return c * 9 / 5 + 32


def location_params(text):
    """Turn user input into OpenWeatherMap query parameters."""
    text = text.strip()
    if not text:
        raise WeatherError("Please enter a city name or ZIP code.")
    if len(text) > 80 or not re.fullmatch(r"[\w\s,.'-]+", text):
        raise WeatherError("That doesn't look like a valid city or ZIP code.")
    # ZIP code, optionally with country: "10001" or "10001,us" or "SW1A 1AA,gb"
    if re.fullmatch(r"[\dA-Za-z -]{3,10},\s*[A-Za-z]{2}", text) and any(ch.isdigit() for ch in text):
        return {"zip": text.replace(" ", "")}
    if re.fullmatch(r"\d{4,6}", text):
        return {"zip": text + ",us"}
    return {"q": text}


def _get(url, params):
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
    except requests.Timeout:
        raise WeatherError("The weather service took too long to respond. Try again.") from None
    except requests.ConnectionError:
        raise WeatherError("No internet connection, or the weather service is unreachable.") from None
    if r.status_code == 401:
        raise WeatherError("Invalid API key. Check OWM_API_KEY (new keys can take up to 2 hours to activate).")
    if r.status_code == 404:
        raise WeatherError("Location not found. Check the spelling, or add a country code, e.g. 'Paris,FR'.")
    if r.status_code == 429:
        raise WeatherError("Too many requests. Wait a minute and try again.")
    if r.status_code != 200:
        raise WeatherError(f"Weather service error (HTTP {r.status_code}).")
    try:
        return r.json()
    except ValueError:
        raise WeatherError("The weather service sent an unreadable response.") from None


# ----------------------------------------------------------------- parsing
def parse_current(data):
    return {
        "city": data["name"],
        "country": data.get("sys", {}).get("country", ""),
        "lat": data["coord"]["lat"],
        "lon": data["coord"]["lon"],
        "temp_c": data["main"]["temp"],
        "feels_c": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "wind_ms": data["wind"]["speed"],
        "description": data["weather"][0]["description"].capitalize(),
        "icon": data["weather"][0]["icon"],
    }


def parse_daily(data, days=5):
    """Group the 3-hour forecast into days: min, max, most common condition."""
    tz = timezone(timedelta(seconds=data.get("city", {}).get("timezone", 0)))
    groups = defaultdict(list)
    for item in data["list"]:
        local = datetime.fromtimestamp(item["dt"], tz)
        groups[local.date()].append(item)
    today = datetime.now(tz).date()
    result = []
    for day in sorted(groups):
        if day <= today:
            continue
        items = groups[day]
        icons = Counter(i["weather"][0]["icon"].replace("n", "d") for i in items)
        descs = Counter(i["weather"][0]["description"] for i in items)
        result.append({
            "day": day.strftime("%a %d %b"),
            "min_c": min(i["main"]["temp_min"] for i in items),
            "max_c": max(i["main"]["temp_max"] for i in items),
            "icon": icons.most_common(1)[0][0],
            "description": descs.most_common(1)[0][0].capitalize(),
        })
    return result[:days]


# WMO weather codes (Open-Meteo) -> (description, OpenWeatherMap icon)
WMO = {
    0: ("Clear sky", "01"), 1: ("Mainly clear", "02"), 2: ("Partly cloudy", "03"),
    3: ("Overcast", "04"), 45: ("Fog", "50"), 48: ("Rime fog", "50"),
    51: ("Light drizzle", "09"), 53: ("Drizzle", "09"), 55: ("Heavy drizzle", "09"),
    61: ("Light rain", "10"), 63: ("Rain", "10"), 65: ("Heavy rain", "10"),
    71: ("Light snow", "13"), 73: ("Snow", "13"), 75: ("Heavy snow", "13"),
    80: ("Rain showers", "09"), 81: ("Rain showers", "09"), 82: ("Violent showers", "09"),
    95: ("Thunderstorm", "11"), 96: ("Thunderstorm, hail", "11"), 99: ("Thunderstorm, hail", "11"),
}


def parse_hourly(data, hours=6):
    times = data["hourly"]["time"]
    temps = data["hourly"]["temperature_2m"]
    codes = data["hourly"]["weather_code"]
    is_day = data["hourly"].get("is_day", [1] * len(times))
    now = datetime.fromisoformat(data["current"]["time"]) if "current" in data else datetime.now()
    result = []
    for t, temp, code, day in zip(times, temps, codes, is_day):
        moment = datetime.fromisoformat(t)
        if moment <= now:
            continue
        desc, icon = WMO.get(code, ("Unknown", "03"))
        result.append({
            "time": moment.strftime("%H:%M"),
            "temp_c": temp,
            "description": desc,
            "icon": icon + ("d" if day else "n"),
        })
        if len(result) == hours:
            break
    return result


# ---------------------------------------------------------------- fetching
def fetch_current(location_text):
    params = location_params(location_text)
    params.update(appid=get_api_key(), units="metric")
    return parse_current(_get(f"{OWM_URL}/weather", params))


def fetch_daily(lat, lon):
    params = {"lat": lat, "lon": lon, "appid": get_api_key(), "units": "metric"}
    return parse_daily(_get(f"{OWM_URL}/forecast", params))


def fetch_hourly(lat, lon):
    params = {
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 2,
        "hourly": "temperature_2m,weather_code,is_day", "current": "temperature_2m",
    }
    return parse_hourly(_get("https://api.open-meteo.com/v1/forecast", params))


def detect_city():
    """Bonus: approximate city from the public IP address (ipinfo.io)."""
    data = _get("https://ipinfo.io/json", {})
    city = data.get("city")
    if not city:
        raise WeatherError("Could not detect your location automatically.")
    return f"{city},{data.get('country', '')}".rstrip(",")
