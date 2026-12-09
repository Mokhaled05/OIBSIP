"""
password_core.py - shared password logic for the CLI and GUI.

Uses the `secrets` module (cryptographically secure) instead of `random`.
`random` is predictable: if someone learns its internal state they can
work out the next "random" values, so it must never be used for passwords.
"""

import math
import secrets
import string

CHARSETS = {
    "uppercase": string.ascii_uppercase,
    "lowercase": string.ascii_lowercase,
    "numbers": string.digits,
    "symbols": "!@#$%^&*()-_=+[]{};:,.?/",
}
AMBIGUOUS = set("0Oo1lI|`'\"")

MIN_LENGTH = 8
MAX_LENGTH = 128


def build_pools(selected, exclude_ambiguous=False):
    """Return {type: characters} for the selected types."""
    pools = {}
    for name in selected:
        chars = CHARSETS[name]
        if exclude_ambiguous:
            chars = "".join(c for c in chars if c not in AMBIGUOUS)
        pools[name] = chars
    return pools


def validate(length, selected):
    """Raise ValueError if the options are not allowed."""
    if not isinstance(length, int):
        raise ValueError("Length must be a whole number.")
    if length < MIN_LENGTH:
        raise ValueError(f"Length must be at least {MIN_LENGTH} characters.")
    if length > MAX_LENGTH:
        raise ValueError(f"Length can't be more than {MAX_LENGTH} characters.")
    if len(selected) < 2:
        raise ValueError("Choose at least 2 character types.")
    unknown = set(selected) - set(CHARSETS)
    if unknown:
        raise ValueError(f"Unknown character type: {', '.join(unknown)}")


def generate_password(length, selected, exclude_ambiguous=False):
    """
    Generate a password that is guaranteed to contain at least one
    character from every selected type.
    """
    validate(length, selected)
    pools = build_pools(selected, exclude_ambiguous)

    # 1) one guaranteed character from each type
    chars = [secrets.choice(pool) for pool in pools.values()]
    # 2) fill the rest from all selected types combined
    everything = "".join(pools.values())
    chars += [secrets.choice(everything) for _ in range(length - len(chars))]
    # 3) shuffle so the guaranteed characters are not always at the start
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def strength(password):
    """
    Return (label, score 0-100, entropy bits).
    Entropy = length x log2(size of the character pool used).
    """
    pool = 0
    if any(c in string.ascii_lowercase for c in password):
        pool += 26
    if any(c in string.ascii_uppercase for c in password):
        pool += 26
    if any(c in string.digits for c in password):
        pool += 10
    if any(c in CHARSETS["symbols"] for c in password):
        pool += len(CHARSETS["symbols"])
    entropy = len(password) * math.log2(pool) if pool else 0

    if entropy < 50:
        label = "Weak"
    elif entropy < 80:
        label = "Medium"
    else:
        label = "Strong"
    score = min(100, int(entropy / 1.2))
    return label, score, round(entropy, 1)
