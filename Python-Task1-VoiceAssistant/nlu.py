"""
nlu.py - small natural language understanding module.

Instead of checking for a single keyword, every intent has a few example
sentences. The user's sentence is compared with every example using a
bag-of-words cosine similarity (after removing filler words and reducing
words to a simple stem). The intent with the highest score wins, as long as
it passes a minimum threshold. Entities (durations, cities, search topics,
email recipients) are then pulled out with regular expressions.
"""

import math
import re
from collections import Counter

STOPWORDS = {
    "a", "an", "the", "please", "can", "could", "would", "you", "me", "my",
    "i", "to", "for", "of", "is", "it", "be", "will", "want", "like",
    "hey", "assistant", "jarvis", "now", "just", "some", "about", "that",
    "this", "on", "in", "at", "us", "tell", "give", "let", "know",
    "what", "whats", "what's", "today", "right", "currently", "outside",
    "there", "going", "how",
}

# Example sentences per intent. More examples = better matching.
INTENT_EXAMPLES = {
    "greeting": [
        "hello", "hi there", "good morning", "hey how are you", "good evening",
    ],
    "time": [
        "what time is it", "current time", "what's the time right now",
        "tell me the time",
    ],
    "date": [
        "what is the date today", "today's date", "what day is it",
        "which day is today",
    ],
    "search": [
        "search for python tutorials", "google machine learning",
        "look up the eiffel tower online", "search the web for robots",
        "find information online about cars",
    ],
    "weather": [
        "what's the weather in cairo", "weather forecast", "is it going to rain",
        "how hot is it outside", "temperature in london",
    ],
    "reminder": [
        "remind me in 10 minutes to call mom", "set a reminder for 5 minutes",
        "set a timer for 30 seconds", "alert me in one hour",
    ],
    "email": [
        "send an email to ahmed", "email my teacher", "write a mail to john",
        "compose email",
    ],
    "question": [
        "who is albert einstein", "what is a black hole", "who was cleopatra",
        "what is machine learning", "tell me about the pyramids",
    ],
    "add_command": [
        "add a new command", "create custom command", "teach you a new command",
    ],
    "help": [
        "what can you do", "help", "list your commands",
    ],
    "exit": [
        "goodbye", "exit", "stop listening", "quit", "bye", "shut down",
    ],
}

THRESHOLD = 0.30


def _stem(word):
    """Very small stemmer: strips common English suffixes."""
    for suffix in ("ing", "ed", "es", "s", "'s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokenize(text):
    words = re.findall(r"[a-z']+", text.lower())
    return [_stem(w) for w in words if w not in STOPWORDS]


def _cosine(a, b):
    ca, cb = Counter(a), Counter(b)
    common = set(ca) & set(cb)
    dot = sum(ca[w] * cb[w] for w in common)
    norm = math.sqrt(sum(v * v for v in ca.values())) * math.sqrt(
        sum(v * v for v in cb.values())
    )
    return dot / norm if norm else 0.0


def detect_intent(text, custom_commands=None):
    """Return (intent_name, score). Custom commands are checked first."""
    lowered = text.lower().strip()
    if custom_commands:
        for phrase in custom_commands:
            if phrase.lower() in lowered:
                return "custom", 1.0

    # Strong patterns that should always win (questions starting with who/what)
    if re.match(r"^(who|what) (is|was|are|were) ", lowered) and not any(
        k in lowered for k in ("time", "date", "day", "weather", "temperature")
    ):
        return "question", 0.9

    tokens = tokenize(text)
    if not tokens:
        return "unknown", 0.0

    best_intent, best_score = "unknown", 0.0
    for intent, examples in INTENT_EXAMPLES.items():
        for example in examples:
            score = _cosine(tokens, tokenize(example))
            if score > best_score:
                best_intent, best_score = intent, score

    if best_score < THRESHOLD:
        return "unknown", best_score
    return best_intent, best_score


# ---------------------------------------------------------------- entities
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fifteen": 15,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "a": 1, "an": 1, "half": 0.5,
}
UNIT_SECONDS = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600}


def extract_duration(text):
    """'in 10 minutes' -> 600 seconds. Returns None if no duration found."""
    m = re.search(
        r"\b(\d+(?:\.\d+)?|" + "|".join(NUMBER_WORDS) + r")\s*"
        r"(second|sec|minute|min|hour)s?",
        text.lower(),
    )
    if not m:
        return None
    raw, unit = m.group(1), m.group(2)
    value = float(raw) if raw[0].isdigit() else NUMBER_WORDS[raw]
    return int(value * UNIT_SECONDS[unit])


def extract_reminder_message(text):
    m = re.search(r"\bto (.+)$", text.lower())
    if m:
        msg = re.sub(r"\bin \S+ (second|sec|minute|min|hour)s?\b", "", m.group(1))
        return msg.strip() or "your reminder"
    return "your reminder"


def extract_city(text):
    m = re.search(r"\b(?:in|at|for) ([a-z][a-z .'-]+?)(?:\?|$| today| tomorrow| now)",
                  text.lower())
    return m.group(1).strip().title() if m else None


def extract_search_query(text):
    lowered = text.lower()
    m = re.search(r"(?:search(?: the web)?(?: for)?|google|look up|find(?: information)?(?: online)?(?: about)?)\s+(.+)", lowered)
    if m:
        query = re.sub(r"\b(online|on the internet|for me)\b", "", m.group(1))
        return query.strip()
    return None


def extract_email_recipient(text):
    m = re.search(r"\bto ([a-z]+)", text.lower())
    return m.group(1) if m else None


def extract_question_topic(text):
    m = re.search(r"(?:who|what) (?:is|was|are|were) (.+)|tell me about (.+)", text.lower())
    if not m:
        return None
    topic = (m.group(1) or m.group(2)).strip(" ?.")
    topic = re.sub(r"^(a|an|the) ", "", topic)
    return topic
