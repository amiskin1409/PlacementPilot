"""Shared skill catalogue, aliases and role packs.

This module is intentionally dependency-free so it can be imported by the
evidence engine, the matching engine and the roadmap generator without any
circular imports.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from contextvars import ContextVar
from functools import lru_cache, wraps
from pathlib import Path

DATA = Path(__file__).with_name("data")

TAXONOMY = json.loads((DATA / "skills.json").read_text(encoding="utf-8"))
TAXONOMY_VERSION = int(TAXONOMY.get("version", 1))

# Optional metadata is supported per skill. The defaults keep older entries
# valid while new entries can add prerequisites, role links and ambiguity
# rules without touching matching code.
DEFAULTS = {
    "subcategory": "",
    "prerequisites": [],
    "roles": [],
    "description": "",
    "ambiguity": [],
}
SKILLS = {row["name"]: row.get("aliases", []) for row in TAXONOMY["skills"]}
RELATED = {row["name"]: row.get("related", {}) for row in TAXONOMY["skills"]}
CATEGORIES = {row["name"]: row.get("category", "other") for row in TAXONOMY["skills"]}
SKILL_META = {
    row["name"]: {**DEFAULTS, **{key: value for key, value in row.items() if key in DEFAULTS}}
    for row in TAXONOMY["skills"]
}

# Category slugs and legacy long labels resolve to one human label so the
# interface never shows two names for the same domain.
CATEGORY_LABELS = {
    "language": "Languages", "Programming languages": "Languages",
    "cs": "CS fundamentals", "Computer science fundamentals": "CS fundamentals",
    "frontend": "Frontend", "Frontend development": "Frontend",
    "backend": "Backend", "Backend development": "Backend",
    "database": "Databases", "Databases": "Databases",
    "ai": "AI & ML", "Artificial intelligence and machine learning": "AI & ML",
    "ml": "ML algorithms", "Machine learning algorithms": "ML algorithms",
    "ai_frameworks": "ML frameworks", "AI and ML frameworks": "ML frameworks",
    "genai": "Generative AI", "Generative AI and LLM engineering": "Generative AI",
    "agentic": "Agentic AI", "Agentic AI": "Agentic AI",
    "providers": "AI providers", "AI development frameworks and providers": "AI providers",
    "vector": "Vector search", "Vector databases and information retrieval": "Vector search",
    "data": "Data science", "Data science and analytics": "Data science",
    "data_engineering": "Data engineering", "Data engineering": "Data engineering",
    "cloud": "Cloud", "Cloud computing": "Cloud",
    "devops": "DevOps & MLOps", "DevOps, MLOps and LLMOps": "DevOps & MLOps",
    "security": "Security", "Cybersecurity": "Security",
    "mobile": "Mobile", "Mobile development": "Mobile",
    "testing": "Testing", "Testing and QA": "Testing",
    "embedded": "Embedded & IoT", "Embedded systems, robotics and IoT": "Embedded & IoT",
    "product": "Product & design", "Product and design": "Product & design",
    "tools": "Tools", "Other useful tools": "Tools",
    "soft": "Professional skills", "other": "Other",
}
CONTACT = re.compile(
    r"(?:https?://|www\.)[^\s<>]+|[\w.+-]+@[\w.-]+\.\w+|"
    r"\b(?:[a-z0-9-]+\.)+(?:com|org|net|io|dev|edu|in)(?:/[^\s<>]*)?", re.I
)


def _near_word(word: str, alias: str) -> bool:
    """True when *word* is one edit away from *alias*.

    Résumés contain joined or lightly misspelled names ("sqllite",
    "postgressql"). One insertion, deletion or substitution is tolerated so a
    typo does not silently erase a skill. The leading letter must match and
    the alias must be at least six characters, which keeps short skills such
    as Java or Git from matching unrelated words.
    """
    a, b = word.casefold(), alias.casefold()
    if a[0] != b[0] or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) < len(b):
        a, b = b, a
    return any(a[:i] + a[i + 1:] == b for i in range(len(a)))


def normalized(text: str) -> str:
    return re.sub(r"[ \t]+", " ", unicodedata.normalize("NFKC", text).replace("‑", "-").replace("–", "-"))


ALIASES = {alias.casefold(): skill for skill, aliases in SKILLS.items() for alias in aliases}
ALIASES.update({skill.casefold(): skill for skill in SKILLS})
TOKEN = re.compile(r"(?<![\w+#])(?:" + "|".join(map(re.escape, sorted(ALIASES, key=len, reverse=True)))
                   + r")(?![\w+#]|&D\b)", re.I)


GO_CONTEXT = re.compile(
    r"(?:languages?|stack|skills?|tools?|technologies)\b[^.;\n]{0,40}\bGo\b|"
    r"(?:using|built (?:in|with)|written in|experience (?:with|in)|knowledge of|"
    r"proficien\w*|familiarity)\s*(?:with|in|:)?\s*\bGo\b|"
    r"\bGo\s*[,/]|[,/]\s*Go\b", re.I)


def allowed_token(token: str, text: str) -> bool:
    if token.casefold() == "go":
        # "go" is an English verb. Only accept it as a language when the line
        # frames it as a skill, or when it stands alone in a requirement list.
        return text.strip().casefold() == "go" or bool(GO_CONTEXT.search(text))
    if token.upper() in {"R", "C"}:
        return token == token.upper()
    if token.casefold() == "mcp":
        # MCP is overloaded. Accept it when the line names the protocol or
        # when it is an explicit requirement/tool-list item.
        return bool(re.search(r"agent|protocol|server|tool|llm|client", text, re.I)
                    or text.strip().casefold() == "mcp"
                    or re.search(r"(?:^|[,;|/]\s*)MCP\b|\bMCP\s*(?:[,;|/]|$)", text))
    return True


_scan_cache = ContextVar("placementpilot_skill_scan", default=None)


def cached_skill_scan(func):
    """Reuse tokenization within one analysis. Never retain candidate text across requests."""
    @wraps(func)
    def run(*args, **kwargs):
        if _scan_cache.get() is not None:
            return func(*args, **kwargs)
        token = _scan_cache.set({})
        try:
            return func(*args, **kwargs)
        finally:
            _scan_cache.reset(token)
    return run


def scan(line: str):
    cache = _scan_cache.get()
    if cache is not None and line in cache:
        return cache[line]
    text = normalized(CONTACT.sub(" ", line))
    skills = dict.fromkeys(ALIASES[m[0].casefold()] for m in TOKEN.finditer(text)
                           if allowed_token(m[0], text))
    result = text, skills
    if cache is not None and len(cache) < 2048:
        cache[line] = result
    return result


def mentions(skill: str, line: str) -> bool:
    if " or " in skill.lower():
        return any(mentions(option, line) for option in re.split(r"\s+or\s+", skill, flags=re.I))
    if skill == "C and C++":
        return mentions("C", line) and mentions("C++", line)
    line, skills = scan(line)
    if skill not in SKILLS:
        return bool(re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", line, re.I))
    if skill in skills:
        return True
    # Only established database spelling variants get typo tolerance.
    if skill == "SQL" and re.search(r"\b(?:SQLlite|postgresSQL)\b", line):
        return True
    if skill in {"SQLite", "PostgreSQL"}:
        return any(_near_word(word, skill) for word in re.findall(r"[A-Za-z]{5,}", line))
    return False


# Combined language names are normalised for display while scans still return
# both languages separately ("C" and "C++").
COMPOSITE_SKILLS = {
    "c/c++": "C and C++",
    "c / c++": "C and C++",
    "c/cpp": "C and C++",
    "c / cpp": "C and C++",
}


def canonical(name: str) -> str:
    name = normalized(name.strip())
    key = name.casefold()
    if key in COMPOSITE_SKILLS:
        return COMPOSITE_SKILLS[key]
    return ALIASES.get(key, name)


SKILL_IDS = {row["name"]: row["id"] for row in TAXONOMY["skills"]}


def skill_identity(name: str) -> dict:
    canonical_name = canonical(name)
    if canonical_name in SKILL_IDS:
        return {"id": SKILL_IDS[canonical_name], "status": "catalogued", "version": TAXONOMY["version"]}
    digest = hashlib.sha256(canonical_name.casefold().encode()).hexdigest()[:16]
    return {"id": "provisional-" + digest, "status": "provisional", "version": TAXONOMY["version"]}


def distinct(names: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for name in names:
        if name.strip():
            value = canonical(name)
            seen.setdefault(value.casefold(), value)
    return list(seen.values())


def skills_in(text: str) -> list[str]:
    """Return canonical skills mentioned in *text*, ordered by first mention."""
    _, skills = scan(text)
    return list(skills)


def stack_skills(line: str) -> list[str]:
    """Retain unfamiliar labels in an explicit stack without guessing from prose."""
    if ":" not in line:
        return skills_in(line)
    _, content = line.split(":", 1)
    found = []
    for item in re.split(r"[,;|]|\s+and\s+", content, flags=re.I):
        value = CONTACT.sub("", item).strip(" .")
        if value:
            found.extend(skills_in(value) or [value])
    return distinct(found)


def related_credit(skill: str, points: dict[str, float]) -> tuple[float, str | None]:
    """Best partial credit available from a related, evidenced skill."""
    best, source = 0.0, None
    for other, weight in RELATED.get(skill, {}).items():
        credit = weight * points.get(other, 0.0)
        if credit > best:
            best, source = credit, other
    return round(min(best, 0.9), 2), source


def category(skill: str) -> str:
    raw = CATEGORIES.get(skill, "other")
    return CATEGORY_LABELS.get(raw, raw)


# The review screen groups the catalogue into six practical buckets. Unknown
# skills stay visible under "other" instead of being guessed into a bucket.
SIX_GROUPS = {
    "language": "languages",
    "frontend": "frontend", "mobile": "frontend",
    "backend": "backend",
    "database": "databases",
    "ai": "ml", "ml": "ml", "ai_frameworks": "ml", "genai": "ml",
    "agentic": "ml", "vector": "ml", "data": "ml", "data_engineering": "ml",
    "cloud": "tools", "devops": "tools", "security": "tools",
    "testing": "tools", "tools": "tools", "product": "tools",
}
GROUP_LABELS = {
    "languages": "Programming languages", "frontend": "Frontend",
    "backend": "Backend", "databases": "Databases", "ml": "Machine learning",
    "tools": "Developer tools", "other": "Other",
}


def skill_group(skill: str) -> str:
    return SIX_GROUPS.get(CATEGORIES.get(skill, "other"), "other")


def normalise_skill_names(names: list[str]) -> list[str]:
    """Expand combined spellings and return one canonical name per skill."""
    expanded: list[str] = []
    for name in names:
        key = normalized(name.strip()).casefold()
        if key in COMPOSITE_SKILLS:
            expanded.extend(["C", "C++"])
        else:
            expanded.append(name)
    return distinct(expanded)


@lru_cache(maxsize=1)
def roles() -> dict[str, dict]:
    return json.loads((DATA / "roles.json").read_text(encoding="utf-8"))


def role(name: str | None) -> dict | None:
    if not name:
        return None
    key = name.strip().lower()
    for rid, pack in roles().items():
        if key in (rid, pack["name"].lower()):
            return {"id": rid, **pack}
    return None


@lru_cache(maxsize=1)
def resources() -> dict[str, list[dict]]:
    return json.loads((DATA / "resources.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def questions() -> list[dict]:
    return json.loads((DATA / "questions.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def jobs() -> list[dict]:
    return json.loads((DATA / "jobs.json").read_text(encoding="utf-8"))
