"""
assistant.py - Python Voice Assistant (Oasis Infobyte, Python Task 1)

Beginner features : voice input, greeting, time/date, web search,
                    "please repeat" error handling, spoken replies.
Advanced features : intent detection from free sentences (nlu.py),
                    email by voice, timed reminders, live weather,
                    general-knowledge answers, user-defined commands.

Run:
    python assistant.py          # microphone mode
    python assistant.py --text   # type instead of speaking (for testing)
"""

import datetime
import json
import os
import smtplib
import sys
import threading
import webbrowser
from email.message import EmailMessage
from pathlib import Path

import requests

import nlu

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
KB_FILE = BASE_DIR / "knowledge_base.json"

TEXT_MODE = "--text" in sys.argv


# ------------------------------------------------------------------ config
def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"assistant_name": "Nova", "contacts": {}, "custom_commands": {}}


def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


CONFIG = load_config()


# ------------------------------------------------------------ speech engine
class Voice:
    """Wraps text-to-speech (pyttsx3) and speech recognition."""

    def __init__(self):
        self.engine = None
        self.recognizer = None
        self.lock = threading.Lock()
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 175)
        except Exception as exc:  # no audio driver available
            print(f"[warning] text-to-speech disabled: {exc}")
        if not TEXT_MODE:
            import speech_recognition as sr
            self.sr = sr
            self.recognizer = sr.Recognizer()
            self.recognizer.pause_threshold = 0.8

    def speak(self, text):
        print(f"{CONFIG.get('assistant_name', 'Nova')}: {text}")
        if self.engine:
            with self.lock:  # reminders may speak from another thread
                self.engine.say(text)
                self.engine.runAndWait()

    def listen(self):
        """Return the recognised sentence, or None if nothing was understood."""
        if TEXT_MODE:
            try:
                return input("You: ").strip() or None
            except EOFError:
                return "exit"
        sr = self.sr
        with sr.Microphone() as source:
            print("Listening...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = self.recognizer.listen(source, timeout=6, phrase_time_limit=10)
            except sr.WaitTimeoutError:
                return None
        try:
            text = self.recognizer.recognize_google(audio)
            print(f"You: {text}")
            return text
        except sr.UnknownValueError:
            return None
        except sr.RequestError:
            self.speak("The speech service is unreachable. Check your internet connection.")
            return None


# ------------------------------------------------------------------ skills
def greet(voice, _text):
    hour = datetime.datetime.now().hour
    part = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
    voice.speak(f"Good {part}! I'm {CONFIG.get('assistant_name', 'Nova')}. How can I help you?")


def tell_time(voice, _text):
    voice.speak("It is " + datetime.datetime.now().strftime("%I:%M %p").lstrip("0"))


def tell_date(voice, _text):
    voice.speak("Today is " + datetime.datetime.now().strftime("%A, %d %B %Y"))


def web_search(voice, text):
    query = nlu.extract_search_query(text)
    if not query:
        voice.speak("What should I search for?")
        query = voice.listen()
        if not query:
            voice.speak("I didn't catch that, so I cancelled the search.")
            return
    webbrowser.open("https://www.google.com/search?q=" + requests.utils.quote(query))
    voice.speak(f"Here are the search results for {query}.")


def weather(voice, text):
    api_key = os.getenv("OWM_API_KEY")
    if not api_key:
        voice.speak("Weather needs an OpenWeatherMap key. Set the OWM_API_KEY environment variable.")
        return
    city = nlu.extract_city(text) or CONFIG.get("default_city", "Cairo")
    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": api_key, "units": "metric"},
            timeout=8,
        )
    except requests.RequestException:
        voice.speak("I couldn't reach the weather service.")
        return
    if r.status_code == 404:
        voice.speak(f"I couldn't find a city called {city}.")
        return
    if r.status_code == 401:
        voice.speak("The weather API key is invalid.")
        return
    data = r.json()
    voice.speak(
        f"In {data['name']} it is {round(data['main']['temp'])} degrees Celsius "
        f"with {data['weather'][0]['description']}. "
        f"Humidity is {data['main']['humidity']} percent."
    )


def reminder(voice, text):
    seconds = nlu.extract_duration(text)
    if seconds is None:
        voice.speak("In how many minutes should I remind you?")
        answer = voice.listen() or ""
        seconds = nlu.extract_duration(answer + " minutes") if answer else None
        if seconds is None:
            voice.speak("Sorry, I couldn't understand the time.")
            return
    message = nlu.extract_reminder_message(text)

    def alert():
        for _ in range(3):
            print("\a", end="", flush=True)  # terminal bell = audible alert
        voice.speak(f"Reminder: {message}")

    timer = threading.Timer(seconds, alert)
    timer.daemon = True
    timer.start()
    minutes, secs = divmod(seconds, 60)
    when = f"{minutes} minutes" if minutes and not secs else f"{seconds} seconds"
    voice.speak(f"Okay, I will remind you to {message} in {when}.")


def send_email(voice, text):
    sender = os.getenv("ASSISTANT_EMAIL")
    password = os.getenv("ASSISTANT_EMAIL_PASSWORD")
    if not sender or not password:
        voice.speak("Email is not set up. Set ASSISTANT_EMAIL and ASSISTANT_EMAIL_PASSWORD first.")
        return
    name = nlu.extract_email_recipient(text)
    contacts = CONFIG.get("contacts", {})
    if not name or name not in contacts:
        voice.speak("Who should I send it to? Say a contact name.")
        name = (voice.listen() or "").lower().strip()
    address = contacts.get(name)
    if not address:
        voice.speak("That contact isn't in my list. Add it to config.json under contacts.")
        return
    voice.speak("What is the subject?")
    subject = voice.listen() or "(no subject)"
    voice.speak("What should the message say?")
    body = voice.listen()
    if not body:
        voice.speak("I didn't get the message, so I cancelled the email.")
        return
    voice.speak(f"Send to {name} with subject {subject}. Should I send it? Say yes or no.")
    if "yes" not in (voice.listen() or "").lower():
        voice.speak("Email cancelled.")
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, address, subject
    msg.set_content(body)
    try:
        host = os.getenv("ASSISTANT_SMTP_HOST", "smtp.gmail.com")
        with smtplib.SMTP_SSL(host, 465, timeout=15) as server:
            server.login(sender, password)
            server.send_message(msg)
        voice.speak("Your email has been sent.")
    except (smtplib.SMTPException, OSError):
        voice.speak("Sorry, the email could not be sent. Check your login settings.")


def answer_question(voice, text):
    topic = nlu.extract_question_topic(text) or text
    # 1) local knowledge base (works offline)
    if KB_FILE.exists():
        with open(KB_FILE, encoding="utf-8") as f:
            kb = json.load(f)
        for key, answer in kb.items():
            if key in topic.lower():
                voice.speak(answer)
                return
    # 2) Wikipedia summary API (free, no key)
    try:
        r = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/"
            + requests.utils.quote(topic.replace(" ", "_")),
            timeout=8,
            headers={"User-Agent": "OIBSIP-VoiceAssistant/1.0"},
        )
        if r.status_code == 200 and r.json().get("extract"):
            sentences = r.json()["extract"].split(". ")
            voice.speak(". ".join(sentences[:2]).rstrip(".") + ".")
            return
    except requests.RequestException:
        pass
    voice.speak(f"I don't know about {topic}. Do you want me to search the web? Say yes or no.")
    if "yes" in (voice.listen() or "").lower():
        web_search(voice, "search " + topic)


def add_custom_command(voice, _text):
    voice.speak("Say the trigger phrase for the new command.")
    phrase = voice.listen()
    if not phrase:
        voice.speak("I didn't catch that.")
        return
    voice.speak("Should it open a website or say a reply? Say website or reply.")
    kind = (voice.listen() or "").lower()
    if "web" in kind:
        voice.speak("Say or type the website address, for example youtube dot com.")
        target = (voice.listen() or "").lower().replace(" dot ", ".").replace(" ", "")
        action = {"type": "open_url", "value": target if target.startswith("http") else "https://" + target}
    else:
        voice.speak("What should I reply?")
        action = {"type": "say", "value": voice.listen() or "Done."}
    CONFIG.setdefault("custom_commands", {})[phrase.lower()] = action
    save_config(CONFIG)
    voice.speak(f"New command saved. Say {phrase} to use it.")


def run_custom(voice, text):
    for phrase, action in CONFIG.get("custom_commands", {}).items():
        if phrase in text.lower():
            if action["type"] == "open_url":
                webbrowser.open(action["value"])
                voice.speak("Opening it now.")
            else:
                voice.speak(action["value"])
            return


def help_menu(voice, _text):
    voice.speak(
        "I can tell the time and date, search the web, read the weather, set reminders, "
        "send emails, answer questions, and learn new commands. Say goodbye to exit."
    )


SKILLS = {
    "greeting": greet, "time": tell_time, "date": tell_date, "search": web_search,
    "weather": weather, "reminder": reminder, "email": send_email,
    "question": answer_question, "add_command": add_custom_command,
    "custom": run_custom, "help": help_menu,
}


# -------------------------------------------------------------------- main
def main():
    voice = Voice()
    greet(voice, "")
    misses = 0
    while True:
        text = voice.listen()
        if not text:
            misses += 1
            voice.speak("Sorry, I didn't understand. Could you please repeat?")
            if misses >= 3:
                voice.speak("Try speaking closer to the microphone.")
                misses = 0
            continue
        misses = 0
        intent, _score = nlu.detect_intent(text, CONFIG.get("custom_commands"))
        if intent == "exit":
            voice.speak("Goodbye! Have a great day.")
            break
        handler = SKILLS.get(intent)
        if handler:
            handler(voice, text)
        else:
            voice.speak("I'm not sure how to help with that. Say help to hear what I can do.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
