"""Deterministic extraction and evidence scoring.

The original Phase 1 review keeps its strict 1 / 0.5 / 0 model. The broader
catalogue lives in catalog.py and is shared with matching, roadmaps and jobs.
"""
import re

from .catalog import SKILLS, distinct, mentions, skills_in

SECTIONS = {
    "education": [
        "education", "academic qualifications", "educational qualifications",
        "academics", "coursework", "relevant coursework",
    ],
    "skills": [
        "skills", "technical skills", "technical skill", "skills & tools",
        "technical skills & tools", "tools & technologies", "technologies",
        "programming languages", "core competencies", "key skills",
        "technical proficiencies", "areas of expertise",
    ],
    "projects": [
        "projects", "academic projects", "personal projects", "key projects",
        "major projects", "selected projects", "project experience",
    ],
    "experience": [
        "experience", "work experience", "professional experience",
        "internships", "internship experience", "employment history",
        "work history", "industrial experience", "training",
    ],
    "achievements": [
        "achievements", "awards", "certifications", "awards & achievements",
        "certifications & awards", "certifications and awards",
        "honors & awards", "honours & awards", "accomplishments",
        "positions of responsibility", "extra-curricular", "extracurricular",
        "publications", "volunteer experience",
    ],
}

# Longest alias first so "work experience" is not read as "experience" plus
# stray text. This matters when a PDF puts the heading and content on one line.
HEADINGS = sorted(
    ((alias, key) for key, variants in SECTIONS.items() for alias in variants),
    key=lambda item: len(item[0]),
    reverse=True,
)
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


def _clean_heading_text(line: str) -> str:
    """Remove bullets/numbering and collapse whitespace before matching."""
    text = line.strip().strip("•·*-–— \t")
    text = re.sub(r"^\(?\d+[.)\]]\s*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _heading(line: str):
    """Return (section, remainder) when *line* is a known section heading.

    Real PDFs often export headings as ALL CAPS, as "Skills: Java, SQL", or
    with the heading and the first item on the same line. A heading must
    either be the whole line or be followed by a colon/dash. This avoids
    treating a bullet such as "Experience with Java" as a heading.
    """
    text = _clean_heading_text(line)
    if not text:
        return None
    lower = text.lower().rstrip(":").strip()
    for alias, key in HEADINGS:
        if lower == alias:
            return key, ""
    for alias, key in HEADINGS:
        match = re.match(r"^" + re.escape(alias) + r"\s*(?:[:–—-]\s*|\s+)(.+)$", text, re.I)
        if match:
            remainder = match.group(1).strip()
            # "Experience with Java" is a bullet, not a heading.
            if key == "experience" and re.match(r"^(with|in|using|of)\b", remainder, re.I):
                continue
            return key, remainder
    return None


def resume_sections(raw):
    out = {k: [] for k in ["summary", *SECTIONS]}
    section = "summary"
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        found = _heading(line)
        if found:
            section, remainder = found
            line = remainder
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
            out[group].extend(skills_in(line))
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
