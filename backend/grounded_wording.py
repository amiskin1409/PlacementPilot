"""Closed edit grammar for optional suggestions. All words originate in the reviewed line."""
import re

ACTION_OPEN = re.compile(r"^I (?=(?:built|developed|tested|designed|implemented|created|wrote|deployed)\b)", re.I)
DIRECTIVE = re.compile(r"(?:\bignore\b.*\binstructions?\b|\boverride\b.*\binstructions?\b|<\|(?:system|assistant))", re.I)


def wording(original):
    if DIRECTIVE.search(original) or not original.strip():
        return original
    if re.search(r"[\x22\x27\x60]|\b(?:not|never|hope|aspire|plan|intend|might|will|would)\b", original, re.I):
        return original
    text = ACTION_OPEN.sub("", " ".join(original.split()))
    # These replacements alter connection/wordiness only, never the action or actor.
    text = re.sub(r"\bin order to\b", "to", text)
    text = re.sub(r"\bwith the aim of\b", "with the goal of", text)
    text = text[0].upper() + text[1:]
    return text if text.endswith((".", "!", "?")) else text + "."


def equivalent(original, candidate):
    safe = wording(original)
    return (candidate in (original, safe) or
            not original.endswith(".") and safe.endswith(".") and candidate == safe[:-1])
