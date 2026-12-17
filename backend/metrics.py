"""Contextual result measurements used by evidence, ATS and writing feedback."""
import re

NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
DURATION = rf"(?:{NUMBER}|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:seconds?|minutes?|hours?|days?)"
METRIC = re.compile(
    rf"\b(?:{NUMBER})\+?\s+(?:concurrent\s+)?(?:users?|requests?|documents?|records?|transactions?|tests?)\b"
    rf"(?:/(?:sec|min|hr|second|minute|hour)s?\b)?"
    rf"|\b(?:reduced|improved|increased|cut|achieved|saved|lowered|raised)\b[^.;\n]{{0,65}}?\b{NUMBER}\s*%"
    rf"|\b(?:saved|generated|increased revenue by|reduced costs? by)\s+(?:USD|INR|[$₹])\s*{NUMBER}"
    rf"|\bfrom\s+{DURATION}\s+to\s+{DURATION}\b"
    rf"|\b{NUMBER}\s*%\s+(?:accuracy|faster|improvement|reduction|precision|recall)\b",
    re.I,
)


def measurements(line: str) -> list[dict]:
    result = []
    for match in METRIC.finditer(line):
        value = match.group()
        if "%" in value and re.search(r"\b(?:exams?|grades?|marks?|GPA|CGPA|class XII|class X)\b",
                                      line[match.start():match.end() + 35].split(".")[0], re.I):
            continue
        if re.search(r"revenue|cost|USD|INR|[$₹]", value, re.I):
            kind = "business impact"
        elif re.search(r"%|seconds?|minutes?|hours?|days?", value, re.I):
            kind = "performance"
        else:
            kind = "scale"
        result.append({"kind": kind, "text": value, "excerpt": line})
    return result
