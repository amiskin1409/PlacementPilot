"""Assessment catalogue, selection, analytics and skill-gap practice mapping.

The existing question bank stays the source of truth.  This module adds stable
topic metadata, category filters, deterministic selection for new assessment
kinds and analytics without exposing answer keys.  It never executes submitted
code and never changes résumé evidence.
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

from . import evidence, match
from .catalog import canonical, questions as question_bank, role as role_pack

DATA = Path(__file__).with_name("data")

QUANT = "Quantitative aptitude"
LOGICAL = "Logical reasoning"
VERBAL = "Verbal ability"
CORE = "Core computer science"
ROLE = "Role-specific"
CODING = "Coding & problem solving"

CATEGORIES = [QUANT, LOGICAL, VERBAL, CORE, ROLE, CODING]
DIFFICULTIES = ("easy", "medium", "hard")
ESTIMATED_SECONDS = {"easy": 60, "medium": 90, "hard": 150}

TOPIC_ALIASES = {
    "percentages": ("Percentages", QUANT),
    "percentage": ("Percentages", QUANT),
    "profitandloss": ("Profit and loss", QUANT),
    "ratio": ("Ratio and proportion", QUANT),
    "ratios": ("Ratio and proportion", QUANT),
    "ratioandproportion": ("Ratio and proportion", QUANT),
    "timeandwork": ("Time and work", QUANT),
    "speeddistanceandtime": ("Speed, distance and time", QUANT),
    "speedanddistance": ("Speed, distance and time", QUANT),
    "rates": ("Speed, distance and time", QUANT),
    "probability": ("Probability", QUANT),
    "permutations": ("Permutations and combinations", QUANT),
    "permutationsandcombinations": ("Permutations and combinations", QUANT),
    "averages": ("Averages", QUANT),
    "ages": ("Ages", QUANT),
    "interest": ("Simple and compound interest", QUANT),
    "simpleinterest": ("Simple and compound interest", QUANT),
    "compoundinterest": ("Simple and compound interest", QUANT),
    "pipesandcisterns": ("Pipes and cisterns", QUANT),
    "mixtures": ("Mixtures", QUANT),
    "hcfandlcm": ("HCF and LCM", QUANT),
    "numbersystems": ("Number systems", QUANT),
    "quantitative": ("Quantitative aptitude", QUANT),
    "numberseries": ("Number series", LOGICAL),
    "series": ("Number series", LOGICAL),
    "analogies": ("Analogies", LOGICAL),
    "analyticalreasoning": ("Analytical reasoning", LOGICAL),
    "logicaldeductions": ("Logical deductions", LOGICAL),
    "datainterpretation": ("Data interpretation", LOGICAL),
    "syllogism": ("Syllogism", LOGICAL),
    "bloodrelations": ("Blood relations", LOGICAL),
    "seating": ("Seating arrangement", LOGICAL),
    "direction": ("Direction sense", LOGICAL),
    "codingdecoding": ("Coding-decoding", LOGICAL),
    "oddoneout": ("Odd one out", LOGICAL),
    "grammar": ("Grammar", VERBAL),
    "vocabulary": ("Vocabulary", VERBAL),
    "sentencecorrection": ("Sentence correction", VERBAL),
    "readingcomprehension": ("Reading comprehension", VERBAL),
    "verbal": ("Verbal ability", VERBAL),
    "datastructures": ("Data structures", CORE),
    "arrays": ("Arrays", CORE),
    "trees": ("Trees", CORE),
    "graphs": ("Graphs", CORE),
    "hashtables": ("Hash tables", CORE),
    "linkedlists": ("Linked lists", CORE),
    "stacks": ("Stacks", CORE),
    "heaps": ("Heaps", CORE),
    "recursion": ("Recursion", CORE),
    "sorting": ("Sorting", CORE),
    "strings": ("Strings", CORE),
    "search": ("Search", CORE),
    "complexity": ("Complexity", CORE),
    "prefixsums": ("Prefix sums", CORE),
    "dynamicprogramming": ("Dynamic programming", CORE),
    "oop": ("Object-oriented programming", CORE),
    "operatingsystems": ("Operating systems", CORE),
    "dbms": ("Database management systems", CORE),
    "databases": ("Database management systems", CORE),
    "sqljoins": ("SQL joins", CORE),
    "computernetworks": ("Computer networks", CORE),
    "networking": ("Computer networks", CORE),
    "softwareengineering": ("Software engineering", CORE),
    "python": ("Python", ROLE),
    "java": ("Java", ROLE),
    "javacollections": ("Java collections", ROLE),
    "javascript": ("JavaScript", ROLE),
    "typescript": ("JavaScript", ROLE),
    "sql": ("SQL", ROLE),
    "react": ("React", ROLE),
    "rest": ("REST APIs", ROLE),
    "http": ("HTTP", ROLE),
    "git": ("Git", ROLE),
    "docker": ("Docker", ROLE),
    "linux": ("Linux", ROLE),
    "html": ("HTML", ROLE),
    "css": ("CSS", ROLE),
    "machinelearning": ("Machine Learning", ROLE),
    "ml": ("Machine Learning", ROLE),
    "dataanalysis": ("Data analysis", ROLE),
    "c++": ("C++", ROLE),
    "loops": ("Loops", ROLE),
    "functions": ("Functions", ROLE),
    "partitioning": ("Partitioning", ROLE),
    "iteration": ("Iteration", CODING),
    "comprehensions": ("Comprehensions", CODING),
    "basics": ("Basics", CODING),
    "caching": ("Caching", CODING),
    "exceptions": ("Exceptions", CODING),
    "lists": ("Lists", CODING),
    "dictionaries": ("Dictionaries", CODING),
    "sets": ("Sets", CODING),
    "ranges": ("Ranges", CODING),
    "types": ("Types", CODING),
    "truthiness": ("Truthiness", CODING),
    "builtins": ("Built-ins", CODING),
}

SKILL_TOPICS = {
    "Java": ["Java", "Java collections", "Object-oriented programming"],
    "Python": ["Python", "Data structures", "Comprehensions"],
    "JavaScript": ["JavaScript", "Types", "Truthiness"],
    "SQL": ["SQL", "Database management systems", "SQL joins"],
    "PostgreSQL": ["SQL", "Database management systems", "SQL joins"],
    "MySQL": ["SQL", "Database management systems", "SQL joins"],
    "Oracle": ["SQL", "Database management systems"],
    "DBMS": ["Database management systems", "SQL joins"],
    "Database Management Systems": ["Database management systems", "SQL"],
    "REST APIs": ["REST APIs", "HTTP"],
    "REST": ["REST APIs", "HTTP"],
    "HTTP": ["HTTP", "Computer networks"],
    "React": ["React", "JavaScript"],
    "Git": ["Git"],
    "Docker": ["Docker", "Linux"],
    "Linux": ["Linux"],
    "Object-Oriented Programming": ["Object-oriented programming", "Java", "Python"],
    "OOP": ["Object-oriented programming", "Java", "Python"],
    "Data Structures": ["Data structures", "Arrays", "Linked lists", "Stacks", "Trees", "Graphs", "Hash tables", "Heaps"],
    "Algorithms": ["Search", "Sorting", "Recursion", "Dynamic programming", "Complexity"],
    "Operating Systems": ["Operating systems"],
    "Computer Networks": ["Computer networks", "HTTP"],
    "Software Engineering": ["Software engineering"],
    "Machine Learning": ["Machine Learning"],
    "Data Analysis": ["Data interpretation", "SQL"],
    "Data Preprocessing": ["Machine Learning"],
    "Feature Engineering": ["Machine Learning"],
    "Model Training": ["Machine Learning"],
    "Model Evaluation": ["Machine Learning"],
    "scikit-learn": ["Machine Learning"],
    "C++": ["C++"],
    "C": ["Loops", "Functions"],
    "HTML": ["HTML"],
    "CSS": ["CSS"],
}

KINDS = [
    {"id": "aptitude", "label": "General placement aptitude", "sections": ["aptitude"],
     "categories": [QUANT, LOGICAL, VERBAL]},
    {"id": "quantitative", "label": "Quantitative aptitude", "sections": ["aptitude"], "categories": [QUANT]},
    {"id": "logical", "label": "Logical reasoning", "sections": ["aptitude"], "categories": [LOGICAL]},
    {"id": "verbal", "label": "Verbal ability", "sections": ["aptitude"], "categories": [VERBAL]},
    {"id": "core", "label": "Core computer science", "sections": ["core"], "categories": [CORE]},
    {"id": "technical", "label": "Role-specific technical", "sections": ["technical", "debugging"],
     "categories": [ROLE]},
    {"id": "coding", "label": "Coding reasoning", "sections": ["coding"], "categories": [CODING, CORE]},
    {"id": "mixed", "label": "Mixed placement assessment", "sections": ["aptitude", "core", "technical", "coding"],
     "categories": []},
]


def key(value: str) -> str:
    return "".join(ch for ch in (value or "").casefold() if ch.isalnum())


def topic_info(topic: str, section: str = "") -> dict:
    display, category = TOPIC_ALIASES.get(
        key(topic), (topic.strip() or "General", _default_category(section)),
    )
    skill = topic if canonical(topic) == topic else canonical(topic)
    return {"topic": display, "category": category, "skill": skill}


def _default_category(section: str) -> str:
    return {
        "aptitude": QUANT, "core": CORE, "technical": ROLE,
        "debugging": ROLE, "coding": CODING,
    }.get(section, ROLE)


def normalise(question: dict) -> dict:
    info = topic_info(question.get("topic", ""), question.get("section", ""))
    difficulty = question.get("difficulty") or "easy"
    return {
        **question,
        "topic_raw": question.get("topic", ""),
        "topic": info["topic"],
        "category": info["category"],
        "skill": question.get("skill") or info["skill"],
        "type": question.get("type") or "mcq",
        "estimated_time": int(question.get("estimated_time") or ESTIMATED_SECONDS.get(difficulty, 90)),
    }


def bank() -> list[dict]:
    return [normalise(question) for question in question_bank()]


def catalogue(items: list[dict] | None = None) -> dict:
    items = items if items is not None else bank()
    topics: dict[str, dict] = {}
    sections: dict[str, int] = defaultdict(int)
    difficulties: dict[str, int] = defaultdict(int)
    for question in items:
        sections[question["section"]] += 1
        difficulties[question["difficulty"]] += 1
        row = topics.setdefault(question["topic"], {
            "topic": question["topic"], "category": question["category"],
            "skill": question["skill"], "count": 0, "sections": set(), "difficulties": defaultdict(int),
        })
        row["count"] += 1
        row["sections"].add(question["section"])
        row["difficulties"][question["difficulty"]] += 1
    topic_rows = []
    for row in sorted(topics.values(), key=lambda item: (item["category"], item["topic"])):
        topic_rows.append({**row, "sections": sorted(row["sections"]), "difficulties": dict(row["difficulties"])})
    by_category: dict[str, list[dict]] = defaultdict(list)
    for row in topic_rows:
        by_category[row["category"]].append(row)
    return {
        "total": len(items),
        "sections": dict(sections),
        "difficulties": dict(difficulties),
        "categories": {name: rows for name, rows in by_category.items()},
        "topics": topic_rows,
        "kinds": KINDS,
    }


def role_topics(pack: dict | None) -> list[str]:
    if not pack:
        return []
    topics = set()
    for skill in [*pack.get("required", []), *pack.get("preferred", [])]:
        topics.update(SKILL_TOPICS.get(skill, []))
        topics.add(canonical(skill))
    return sorted(topics)


def _filter(items: list[dict], *, role: str, sections: list[str] | None = None,
            categories: list[str] | None = None, topics: list[str] | None = None,
            difficulty: str | None = None, kind: str | None = None,
            pack: dict | None = None) -> list[dict]:
    kind_row = next((row for row in KINDS if row["id"] == kind), None) if kind else None
    allowed_sections = set(sections or [])
    if kind_row:
        allowed_sections = set(kind_row["sections"])
        if kind_row["categories"]:
            categories = list(kind_row["categories"])
    if kind == "role":
        allowed_sections = set()
        topics = sorted(set(topics or []) | set(role_topics(pack)))
    wanted_topics = {key(value) for value in (topics or [])}
    wanted_categories = set(categories or [])
    pool = []
    for question in items:
        if "all" not in question.get("roles", []) and role not in question.get("roles", []):
            continue
        if allowed_sections and question["section"] not in allowed_sections:
            continue
        if wanted_categories and question["category"] not in wanted_categories:
            continue
        if wanted_topics and key(question["topic"]) not in wanted_topics and key(question["topic_raw"]) not in wanted_topics:
            continue
        if difficulty and question["difficulty"] != difficulty:
            continue
        pool.append(question)
    return pool


def pick(items: list[dict], *, role: str, kind: str | None = None, sections: list[str] | None = None,
         categories: list[str] | None = None, topics: list[str] | None = None,
         difficulty: str | None = None, count: int = 10, per_section: int | None = None,
         seen: set[str] | None = None, pack: dict | None = None,
         rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.SystemRandom()
    seen = seen or set()
    pool = _filter(items, role=role, sections=sections, categories=categories,
                   topics=topics, difficulty=difficulty, kind=kind, pack=pack)
    if not pool:
        return []
    chosen: list[dict] = []
    if per_section:
        groups: dict[str, list[dict]] = defaultdict(list)
        for question in pool:
            groups[question["section"]].append(question)
        for section in sorted(groups):
            fresh = [item for item in groups[section] if item["id"] not in seen]
            reused = [item for item in groups[section] if item["id"] in seen]
            rng.shuffle(fresh)
            rng.shuffle(reused)
            chosen.extend((fresh + reused)[:per_section])
    else:
        fresh = [item for item in pool if item["id"] not in seen]
        reused = [item for item in pool if item["id"] in seen]
        rng.shuffle(fresh)
        rng.shuffle(reused)
        chosen = (fresh + reused)[:count]
    unique: dict[str, dict] = {}
    for question in chosen:
        unique.setdefault(question["id"], question)
    result = list(unique.values())
    rng.shuffle(result)
    return result


def gap_recommendations(snapshot: dict, role_id: str = "", items: list[dict] | None = None,
                        limit: int = 8) -> list[dict]:
    """Map documented résumé gaps to existing practice topics.

    The mapping is deterministic and additive: a question is only suggested when
    its topic is explicitly linked to the skill.  Nothing is scored.
    """
    items = items if items is not None else bank()
    pack = role_pack(role_id) if role_id else None
    insight = match.insights(snapshot, pack)
    recommendations = []
    for row in insight.get("rows", []):
        if row.get("exact", 0) >= 1 and row.get("primary_state") not in ("verify", "missing"):
            continue
        skill = row["skill"]
        topics = SKILL_TOPICS.get(skill, [])
        if not topics:
            topics = [canonical(skill)]
        wanted = {key(topic) for topic in topics}
        matching = [item for item in items if key(item["topic"]) in wanted
                    or key(item["topic_raw"]) in wanted
                    or key(item["skill"]) == key(canonical(skill))]
        if not matching:
            continue
        sections = sorted({item["section"] for item in matching})
        recommendations.append({
            "skill": skill,
            "state": row.get("primary_state") or row.get("evidence_state"),
            "priority": "required" if skill in insight.get("required", []) else "preferred",
            "topics": sorted({item["topic"] for item in matching}),
            "sections": sections,
            "available": len(matching),
            "count": min(8, len(matching)),
            "reason": "This requirement is documented as a gap in your reviewed r\u00e9sum\u00e9. "
                      "Practice questions only; completing them does not add r\u00e9sum\u00e9 evidence.",
        })
        if len(recommendations) >= limit:
            break
    recommendations.sort(key=lambda item: (item["priority"] != "required", -item["available"]))
    return recommendations


def attempt_view(row) -> dict:
    """Normalise an attempt row for analytics without answer keys."""
    result = {}
    if row.get("result"):
        try:
            result = json.loads(row["result"]) if isinstance(row["result"], str) else dict(row["result"])
        except (TypeError, ValueError):
            result = {}
    return {
        "id": row["id"], "role": row["role"], "status": row["status"],
        "started": row["started"], "submitted": row.get("submitted"),
        "total": row["total"] or 0,
        "score": row.get("score") or 0,
        "percent": result.get("percent") or (round(100 * (row.get("score") or 0) / row["total"], 1)
                                             if row.get("total") else 0),
        "sections": json.loads(row["sections"]) if isinstance(row["sections"], str) else row["sections"],
        "per_topic": result.get("per_topic") or {},
        "per_section": result.get("per_section") or {},
        "kind": row.get("kind") or result.get("kind") or "",
        "timed": bool(row.get("timed", 1)),
    }


def analytics(rows: list, items: list[dict] | None = None) -> dict:
    items = items if items is not None else bank()
    views = [attempt_view(row) for row in rows]
    submitted = [view for view in views if view["status"] == "submitted"]
    topic_stats: dict[str, dict] = {}
    for view in submitted:
        for topic, stats in (view.get("per_topic") or {}).items():
            bucket = topic_stats.setdefault(topic, {"correct": 0, "total": 0, "attempts": 0})
            bucket["correct"] += stats.get("correct", 0)
            bucket["total"] += stats.get("total", 0)
            bucket["attempts"] += 1
    topics = []
    for topic, stats in topic_stats.items():
        percent = round(100 * stats["correct"] / stats["total"], 1) if stats["total"] else 0
        topics.append({**stats, "topic": topic, "percent": percent})
    weak = sorted((row for row in topics if row["total"] >= 1 and row["percent"] < 60),
                  key=lambda row: (row["percent"], -row["total"]))[:6]
    comparable: dict[str, list[dict]] = defaultdict(list)
    for view in submitted:
        comparable[f"{view['role']}|{','.join(sorted(view['sections']))}"].append(view)
    improvements = []
    for group, views_ in comparable.items():
        ordered = sorted(views_, key=lambda item: item["submitted"] or 0)
        if len(ordered) >= 2:
            last, previous = ordered[-1], ordered[-2]
            improvements.append({
                "group": group, "previous": previous["percent"], "latest": last["percent"],
                "delta": round(last["percent"] - previous["percent"], 1),
            })
    next_topic = None
    if weak:
        candidate = next((row for row in items if key(row["topic"]) == key(weak[0]["topic"])), None)
        if candidate:
            next_topic = {"topic": candidate["topic"], "section": candidate["section"],
                          "category": candidate["category"], "available": sum(
                              1 for item in items if key(item["topic"]) == key(candidate["topic"]))}
    average = round(sum(view["percent"] for view in submitted) / len(submitted), 1) if submitted else 0
    return {
        "attempts": len(views),
        "submitted": len(submitted),
        "active": sum(1 for view in views if view["status"] == "active"),
        "average": average,
        "recent": sorted(submitted, key=lambda item: item["submitted"] or 0, reverse=True)[:8],
        "topics": sorted(topics, key=lambda row: row["topic"]),
        "weak_topics": weak,
        "improvements": improvements,
        "next": next_topic,
        "note": "Scores describe practice performance only. They are not hiring predictions or résumé evidence.",
    }


def coding_problems() -> list[dict]:
    path = DATA / "coding_problems.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))
