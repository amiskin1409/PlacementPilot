"""Deterministic extraction and evidence scoring for the Java backend pilot."""
import re

SKILLS = {
    "Java": ["java"], "Spring Boot": ["spring boot", "springboot"],
    "REST APIs": ["rest api", "rest apis", "restful api", "restful apis", "rest endpoint", "rest endpoints"],
    "SQL": ["sql", "structured query language"], "PostgreSQL": ["postgres", "postgresql"],
    "Git": ["git"], "Docker": ["docker"], "JUnit": ["junit", "junit5", "junit 5"],
    "Maven": ["maven"], "Hibernate": ["hibernate"], "Python": ["python"],
    "JavaScript": ["javascript"], "TypeScript": ["typescript"],
}
SECTIONS = {
    "education": ["education", "coursework", "relevant coursework", "academic qualifications"],
    "skills": ["skills", "technical skills", "technologies"],
    "projects": ["projects", "academic projects", "personal projects"],
    "experience": ["experience", "work experience", "internships", "professional experience"],
    "achievements": ["achievements", "awards", "certifications"],
}
ACTION = re.compile(r"\b(built|created|designed|implemented|developed|wrote|tested|deployed|integrated|maintained|optimized|automated|queried|used|refactored)\b", re.I)
UNSUPPORTED = re.compile(r"\b(no|not|never|without|planning|plan to|hope to|want to|will|tutorial|learning to)\b", re.I)
DEMO_JD = """Java Backend Internship
Required skills: Java, SQL, REST APIs
Preferred skills: Git and Spring Boot
Responsibilities: Build and test services for the campus library.
Eligibility: Third-year CSE students.
Deadline: 15 January 2027"""
ROLE = """Java backend preparation
Required skills: Java, SQL, REST APIs
Preferred skills: Spring Boot, Git
Responsibilities: Build reliable backend services."""
DEMO_RESUMES = [
    "Asha Rao\nEducation\nThird-year CSE student\nProjects\nBuilt a Java lending tracker for our campus library.\nWrote SQL queries to report overdue books.\nSkills\nJava, SQL, Git",
    "Dev Shah\nEducation\nThird-year CSE student\nProjects\nDeveloped a Java inventory tool for the college store.\nWrote SQL queries to track orders by date.\nSkills\nJava, SQL, Git",
]


def mentions(skill, line):
    return any(re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", line, re.I)
               for a in SKILLS.get(skill, [skill]))


def canonical(name):
    name = name.strip()
    return next((k for k, aliases in SKILLS.items() if name.casefold() in [k.casefold(), *aliases]), name)


def distinct(names):
    seen = {}
    for name in names:
        if name.strip():
            value = canonical(name)
            seen.setdefault(value.casefold(), value)
    return list(seen.values())


def resume_sections(raw):
    out = {k: [] for k in ["summary", *SECTIONS]}
    section = "summary"
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        head, colon, tail = line.partition(":")
        heading = next((k for k, variants in SECTIONS.items() if head.lower().strip() in variants), None)
        if heading:
            section = heading
            line = tail.strip() if colon else ""
        if line:
            out[section].append(line)
    return out


def parse_target(raw):
    out = {k: [] for k in ["required", "preferred", "responsibilities", "eligibility", "deadlines"]}
    group = "required"
    for line in filter(None, map(str.strip, raw.splitlines())):
        lower = line.lower()
        if re.search(r"\b(internship|preparation|engineer|developer)\s*$", lower) and ":" not in line:
            continue
        for field, pattern in [
            ("deadlines", r"deadline|apply by|closing date"),
            ("eligibility", r"eligib|minimum cgpa|graduation year"),
            ("responsibilities", r"responsibilit|duties"),
            ("preferred", r"preferred|nice.to.have|desirable"),
            ("required", r"required|must.have|requirements|mandatory"),
        ]:
            if re.search(pattern, lower):
                group = field
                break
        if group in ("required", "preferred"):
            matches = [k for k in SKILLS if mentions(k, line)]
            out[group].extend(sorted(matches, key=lambda k: min(lower.index(a) for a in SKILLS[k] if a in lower)))
        else:
            out[group].append(line)
    for key in ["required", "preferred"]:
        out[key] = distinct(out[key])
    return out


def concrete(line):
    return bool(ACTION.search(line) and len(line.split()) >= 6 and not UNSUPPORTED.search(line))


def evaluate(skill, snapshot):
    best = dict(points=0, excerpt="", source="", why="No matching skill evidence found.")
    for section, lines in snapshot["sections"].items():
        for line in lines:
            if not mentions(skill, line) or UNSUPPORTED.search(line):
                continue
            supported = section in ("projects", "experience", "education") and concrete(line)
            points = 1 if supported else 0.5
            if points > best["points"]:
                best = dict(points=points, excerpt=line, source=section,
                            why="Named skill in a concrete activity." if supported else "Skill mentioned without a supporting activity.")
    decision = snapshot["decisions"].get(skill, {})
    if decision.get("kind") == "confirmed":
        best = dict(points=1, excerpt=decision["detail"], source="Student confirmation",
                    why="Student confirmed a concrete activity using this skill.")
    return dict(skill=skill, decision=decision, **best)


def report(s):
    result = {}
    for group in ["required", "preferred"]:
        rows = [evaluate(skill, s) for skill in s["target"][group]]
        result[group] = rows
        result[group + "_score"] = round(100 * sum(r["points"] for r in rows) / len(rows), 1) if rows else None
    return result


def proposals(s):
    items = []
    rows = report(s)["required"]
    for row in rows:
        if row["decision"].get("kind") == "confirmed":
            items.append(dict(key="fact:" + row["skill"], label="Add confirmed evidence", before="", after=row["excerpt"]))
    for section in ["projects", "skills"]:
        original = s["sections"].get(section, [])
        ordered = sorted(original, key=lambda line: -sum(mentions(r["skill"], line) for r in rows))
        if original != ordered:
            items.append(dict(key="order:" + section, label="Prioritise relevant " + section,
                              before="\n".join(original), after="\n".join(ordered)))
    for i, line in enumerate(s["sections"].get("projects", [])):
        cleaner = re.sub(r"^(?:I |My role was to )", "", line).strip()
        if cleaner != line and cleaner:
            items.append(dict(key=f"bullet:{i}", label="Tighten project bullet", before=line, after=cleaner[:1].upper()+cleaner[1:]))
    for skill in s["target"]["preferred"]:
        d = s["decisions"].get(skill, {})
        if skill not in s["target"]["required"] and d.get("kind") == "confirmed":
            items.append(dict(key="fact:" + skill, label="Add confirmed evidence", before="", after=d["detail"]))
    return items


def version(s):
    sections = {k: list(v) for k, v in s["sections"].items()}
    for item in proposals(s):
        if item["key"] not in s["approved"]:
            continue
        key, suffix = item["key"].split(":", 1)
        if key == "order":
            sections[suffix] = item["after"].splitlines()
        elif key == "bullet":
            index = sections["projects"].index(item["before"])
            sections["projects"][index] = item["after"]
        else:
            sections.setdefault("confirmed evidence", []).append(item["after"])
    return sections
