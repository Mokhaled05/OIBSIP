"""emoji_map.py - converts :shortcodes: into Unicode emoji."""

import re

EMOJI = {
    "smile": "😄", "grin": "😁", "joy": "😂", "laughing": "😆", "wink": "😉",
    "blush": "😊", "heart_eyes": "😍", "cool": "😎", "thinking": "🤔",
    "neutral": "😐", "sad": "😢", "cry": "😭", "angry": "😠", "scream": "😱",
    "sleepy": "😴", "party": "🥳", "heart": "❤️", "broken_heart": "💔",
    "thumbsup": "👍", "+1": "👍", "thumbsdown": "👎", "-1": "👎", "clap": "👏",
    "wave": "👋", "pray": "🙏", "ok": "👌", "muscle": "💪", "fire": "🔥",
    "star": "⭐", "sparkles": "✨", "100": "💯", "tada": "🎉", "rocket": "🚀",
    "eyes": "👀", "coffee": "☕", "pizza": "🍕", "check": "✅", "x": "❌",
    "warning": "⚠️", "bulb": "💡", "robot": "🤖", "snake": "🐍", "computer": "💻",
}

_PATTERN = re.compile(r":([a-z0-9_+\-]+):")


def emojize(text):
    """':smile: hi :rocket:' -> '😄 hi 🚀'. Unknown codes are left as they are."""
    return _PATTERN.sub(lambda m: EMOJI.get(m.group(1), m.group(0)), text)
