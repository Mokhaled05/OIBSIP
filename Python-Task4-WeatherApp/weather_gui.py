"""
weather_gui.py - Advanced tier: tkinter weather app with icons,
6-hour and 5-day forecasts, °C/°F toggle and IP location detection.

Run:  python weather_gui.py
Needs: environment variable OWM_API_KEY (free key from openweathermap.org)
"""

import io
import threading
import tkinter as tk

import requests
from PIL import Image, ImageTk

from weather_core import (
    ICON_URL, WeatherError, c_to_f, detect_city, fetch_current, fetch_daily, fetch_hourly,
)

BG = "#16324f"
CARD = "#1f4268"
FG = "#ffffff"
MUTED = "#b9cde4"
ERROR = "#ffb4a9"


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather App")
        self.geometry("760x640")
        self.minsize(720, 600)
        self.configure(bg=BG)

        self.celsius = True
        self.data = None          # last successful result
        self.icon_cache = {}      # icon code + size -> PhotoImage
        self.icon_bytes = {}      # icon code -> downloaded PNG bytes

        self._build_search()
        self._build_current()
        self._build_forecasts()
        self.city_entry.focus()

    # ------------------------------------------------------------- layout
    def _build_search(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20, pady=(18, 6))
        self.city_var = tk.StringVar()
        self.city_entry = tk.Entry(bar, textvariable=self.city_var, font=("Segoe UI", 13),
                                   relief="flat", bg="#eef4fb")
        self.city_entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.city_entry.bind("<Return>", lambda e: self.search())
        self._button(bar, "Get Weather", self.search).pack(side="left", padx=(8, 0))
        self._button(bar, "📍 My location", self.use_my_location).pack(side="left", padx=(8, 0))
        self.unit_btn = self._button(bar, "°F", self.toggle_unit)
        self.unit_btn.pack(side="left", padx=(8, 0))

        self.message = tk.Label(self, text="Type a city (e.g. Cairo, Paris,FR) or ZIP code (10001,us)",
                                bg=BG, fg=MUTED, font=("Segoe UI", 10))
        self.message.pack(anchor="w", padx=20)

    def _button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg="#3d7be0", fg=FG,
                         activebackground="#2f66c2", activeforeground=FG, relief="flat",
                         font=("Segoe UI", 10, "bold"), padx=12, pady=6, cursor="hand2")

    def _build_current(self):
        card = tk.Frame(self, bg=CARD, padx=20, pady=14)
        card.pack(fill="x", padx=20, pady=10)
        self.icon_label = tk.Label(card, bg=CARD)
        self.icon_label.pack(side="left")
        info = tk.Frame(card, bg=CARD)
        info.pack(side="left", padx=14, fill="x", expand=True)
        self.city_label = tk.Label(info, text="—", bg=CARD, fg=FG, font=("Segoe UI", 16, "bold"))
        self.city_label.pack(anchor="w")
        self.temp_label = tk.Label(info, text="", bg=CARD, fg=FG, font=("Segoe UI", 36, "bold"))
        self.temp_label.pack(anchor="w")
        self.desc_label = tk.Label(info, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 12))
        self.desc_label.pack(anchor="w")
        self.details_label = tk.Label(card, text="", bg=CARD, fg=FG, font=("Segoe UI", 11),
                                      justify="left")
        self.details_label.pack(side="right")

    def _build_forecasts(self):
        tk.Label(self, text="NEXT 6 HOURS", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(6, 2))
        self.hourly_frame = tk.Frame(self, bg=BG)
        self.hourly_frame.pack(fill="x", padx=20)
        tk.Label(self, text="NEXT 5 DAYS", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(14, 2))
        self.daily_frame = tk.Frame(self, bg=BG)
        self.daily_frame.pack(fill="x", padx=20)

    # ------------------------------------------------------------ helpers
    def fmt(self, temp_c):
        return f"{temp_c:.0f}°C" if self.celsius else f"{c_to_f(temp_c):.0f}°F"

    def download_icons(self, codes):
        """Runs in the background thread: fetch PNG bytes only."""
        for code in codes:
            if code not in self.icon_bytes:
                try:
                    r = requests.get(ICON_URL.format(code=code), timeout=6)
                    if r.status_code == 200:
                        self.icon_bytes[code] = r.content
                except requests.RequestException:
                    pass  # a missing icon is not worth an error

    def get_icon(self, code, size):
        """Runs in the main thread: turn the bytes into a Tk image."""
        key = (code, size)
        if key not in self.icon_cache:
            raw = self.icon_bytes.get(code)
            if raw is None:
                return None
            try:
                img = Image.open(io.BytesIO(raw)).resize((size, size))
            except OSError:
                return None
            self.icon_cache[key] = ImageTk.PhotoImage(img)
        return self.icon_cache[key]

    def show_message(self, text, error=False):
        self.message.configure(text=text, fg=ERROR if error else MUTED)

    # ------------------------------------------------------------ actions
    def search(self):
        place = self.city_var.get().strip()
        if not place:
            self.show_message("Please enter a city name or ZIP code.", error=True)
            return
        self.show_message("Loading…")
        # network calls run in a background thread so the window never freezes
        threading.Thread(target=self._load, args=(place,), daemon=True).start()

    def use_my_location(self):
        self.show_message("Detecting your location…")

        def work():
            try:
                city = detect_city()
            except WeatherError as err:
                self.after(0, self.show_message, str(err), True)
                return
            self.after(0, self.city_var.set, city)
            self._load(city)

        threading.Thread(target=work, daemon=True).start()

    def _load(self, place):
        try:
            current = fetch_current(place)
            daily = fetch_daily(current["lat"], current["lon"])
            try:
                hourly = fetch_hourly(current["lat"], current["lon"])
            except WeatherError:
                hourly = []  # hourly is extra; don't fail the whole search
        except WeatherError as err:
            self.after(0, self.show_message, str(err), True)
            return
        except (KeyError, TypeError, ValueError):
            self.after(0, self.show_message, "Unexpected data from the weather service.", True)
            return
        self.download_icons([current["icon"]] + [x["icon"] for x in daily + hourly])
        self.data = {"current": current, "daily": daily, "hourly": hourly}
        self.after(0, self.render)

    def toggle_unit(self):
        self.celsius = not self.celsius
        self.unit_btn.configure(text="°F" if self.celsius else "°C")
        if self.data:
            self.render()

    # ------------------------------------------------------------- render
    def render(self):
        cur = self.data["current"]
        self.show_message("Updated ✓")
        self.icon_label.configure(image=self.get_icon(cur["icon"], 100) or "")
        self.city_label.configure(text=f"{cur['city']}, {cur['country']}")
        self.temp_label.configure(text=self.fmt(cur["temp_c"]))
        self.desc_label.configure(text=f"{cur['description']} · feels like {self.fmt(cur['feels_c'])}")
        self.details_label.configure(
            text=f"💧 Humidity  {cur['humidity']}%\n"
                 f"💨 Wind      {cur['wind_ms']} m/s ({cur['wind_ms'] * 3.6:.0f} km/h)"
        )

        for frame in (self.hourly_frame, self.daily_frame):
            for child in frame.winfo_children():
                child.destroy()

        if not self.data["hourly"]:
            tk.Label(self.hourly_frame, text="Hourly forecast unavailable", bg=BG,
                     fg=MUTED).pack(anchor="w")
        for h in self.data["hourly"]:
            self._tile(self.hourly_frame, h["time"], h["icon"], self.fmt(h["temp_c"]), h["description"])

        for d in self.data["daily"]:
            self._tile(self.daily_frame, d["day"], d["icon"],
                       f"{self.fmt(d['max_c'])} / {self.fmt(d['min_c'])}", d["description"])

    def _tile(self, parent, title, icon, temp, desc):
        tile = tk.Frame(parent, bg=CARD, padx=8, pady=8)
        tile.pack(side="left", padx=(0, 8), fill="y", expand=True)
        tk.Label(tile, text=title, bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack()
        tk.Label(tile, image=self.get_icon(icon, 48) or "", bg=CARD).pack()
        tk.Label(tile, text=temp, bg=CARD, fg=FG, font=("Segoe UI", 11, "bold")).pack()
        tk.Label(tile, text=desc, bg=CARD, fg=MUTED, font=("Segoe UI", 8), wraplength=90).pack()


if __name__ == "__main__":
    WeatherApp().mainloop()
