# Python Task 1 – Voice Assistant

A desktop voice assistant called **Nova**. It listens through the microphone, works out what you want from a normal spoken sentence, and replies out loud.

Tier completed: **Advanced** (it also covers every Beginner feature).

## Features

| Beginner tier | Advanced tier |
|---|---|
| Voice input with `speech_recognition` | Intent detection from free sentences (`nlu.py`), not just keyword matching |
| Replies to "Hello" with a greeting | Sends an email by voice with `smtplib`, after a yes/no confirmation |
| Tells the current time and date | Timed reminders with an audible alert (`threading.Timer`) |
| Opens a web search for any topic | Live weather from OpenWeatherMap |
| Asks you to repeat if it didn't understand | General-knowledge answers (local knowledge base, then the Wikipedia summary API) |
| Speaks every reply with `pyttsx3` | Add your own commands by voice; they're saved in `config.json` |

## How the intent detection works

Each intent (time, weather, reminder, etc.) has a few example sentences. Nova removes filler words and simple word endings from your sentence, then compares it with every example using cosine similarity on word counts. The closest intent wins if its score is above 0.30. Regular expressions then pull out the details: the duration ("in 10 minutes"), the city ("in Alexandria"), the search topic and the email recipient.

So "how hot is it outside", "is it going to rain" and "what's the weather in Cairo" all go to the weather skill, even though they share no single keyword.

## Project files

```
Python-Task1-VoiceAssistant/
├── assistant.py          # main loop, speech in/out, all skills
├── nlu.py                # intent detection + entity extraction
├── config.json           # assistant name, default city, contacts, custom commands
├── knowledge_base.json   # offline answers for the Q&A skill
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
```

On Windows, if PyAudio fails to install, run `pip install pipwin` then `pipwin install pyaudio`. On Linux, run `sudo apt install portaudio19-dev espeak` first.

Optional environment variables (never put these in code or commit them):

| Variable | Used for |
|---|---|
| `OWM_API_KEY` | Weather (free key from openweathermap.org) |
| `ASSISTANT_EMAIL` | Test/dummy Gmail address that sends the email |
| `ASSISTANT_EMAIL_PASSWORD` | Gmail **App Password** for that account (not the normal password) |

## Running

```bash
python assistant.py          # speak to it
python assistant.py --text   # type instead (handy for testing without a mic)
```

Things to try:
- "Hello"
- "What time is it?" / "Which day is it?"
- "Search for robotic arm tutorials"
- "What's the weather like in Alexandria?"
- "Remind me in 2 minutes to check the oven"
- "Send an email to test"
- "Who is Nikola Tesla?"
- "Add a new command"
- "Goodbye"

## Privacy: what data is processed and how

- **Voice audio:** recorded only while "Listening..." is shown. It's sent to Google's free Web Speech API to turn it into text, because `recognize_google` runs on Google's servers, not on your computer. Nova doesn't save any audio.
- **Recognised text:** handled in memory and printed to the terminal. It's never written to disk, except when you deliberately add a custom command (the trigger phrase and reply go into `config.json`).
- **Web search:** your search topic is sent to Google through your default browser.
- **Weather:** only the city name and API key are sent to OpenWeatherMap.
- **Questions:** the topic is sent to the Wikipedia API only when it isn't in the local `knowledge_base.json`.
- **Email:** the recipient, subject and body are sent through your own SMTP account. Login details come from environment variables and are never stored in project files.
- **Offline option:** to keep audio on your own machine, replace `recognize_google` with `recognize_vosk` and an offline Vosk model.

## Demo video checklist

1. Title card (2 s): full name, Python Programming, Task 1 – Voice Assistant
2. Greeting, time and date
3. Web search opening the browser
4. Weather, a short reminder (e.g. 20 seconds) going off, and a knowledge question
5. Adding a custom command, then using it
6. Email to the test inbox (show the email arriving)
