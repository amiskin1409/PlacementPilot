"""Deterministic extraction and evidence scoring.

The original Phase 1 review keeps its strict 1 / 0.5 / 0 model. The broader
catalogue lives in catalog.py and is shared with matching, roadmaps and jobs.
"""
import re
import unicodedata
from urllib.parse import urlsplit

from .requirements_parser import parse_target
from .metrics import measurements
from .catalog import canonical, distinct, mentions, skills_in, stack_skills

SECTIONS = {
    "education": [
        "education", "academic qualifications", "educational qualifications",
        "academics", "coursework", "relevant coursework",
    ],
    "skills": [
        "skills", "technical skills", "technical skill", "skills & tools",
        "technical skills & tools", "tools & technologies", "technologies",
        "programming languages", "core competencies", "key skills",
        "technical proficiencies", "areas of expertise", "technical expertise",
        "tools and technologies", "technical skills & expertise", "professional skills",
    ],
    "projects": [
        "projects", "academic projects", "personal projects", "key projects",
        "technical projects", "research projects", "ai projects", "major projects",
        "selected projects", "project experience", "projects & research",
        "projects and research", "academic projects & research",
    ],
    "experience": [
        "experience", "work experience", "professional experience",
        "internships", "internship experience", "employment history",
        "relevant experience", "work history", "industrial experience", "training",
    ],
    "achievements": [
        "achievements", "awards", "certifications", "awards & achievements",
        "certifications & awards", "certifications and awards",
        "honors & awards", "honours & awards", "accomplishments",
        "positions of responsibility", "extra-curricular", "extracurricular",
        "publications", "volunteer experience", "certifications & training",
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
    text = unicodedata.normalize("NFKC", line).strip().strip("•·*-–— \t")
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
        if lower == alias or lower.replace(" ", "") == alias.replace(" ", ""):
            return key, ""
    for alias, key in HEADINGS:
        match = re.match(r"^" + re.escape(alias) + r"\s*([:–—-])\s*(.+)$", text, re.I)
        if match:
            separator, remainder = match.group(1), match.group(2).strip()
            if key == "projects" and "/" in remainder and all(
                skills_in(part) for part in remainder.split("/")
            ):
                return key, ""
            # "PROJECTS — GEN AI / AGENTIC AI" is a section subtitle, not a
            # project. Only dash-separated all-caps headings get this
            # treatment; "TECHNICAL SKILLS: PYTHON" still yields its content.
            if (key in ("projects", "experience") and separator in "–—-"
                    and text.upper() == text and not ACTION.search(remainder)
                    and len(remainder.split()) <= 10):
                return key, ""
            # "Experience with Java" is a bullet, not a heading.
            if key == "experience" and re.match(r"^(with|in|using|of)\b", remainder, re.I):
                continue
            return key, remainder
    # Some PDF extractors omit the separator after an all-caps skills heading.
    for alias in SECTIONS["skills"]:
        prefix = alias.upper() + " "
        if text.startswith(prefix) and skills_in(text[len(prefix):]):
            return "skills", text[len(prefix):]
    return None


def resume_sections(raw):
    out = {k: [] for k in ["summary", *SECTIONS]}
    section = "summary"
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        found = None if section == "projects" and STACK.match(line) else _heading(line)
        if not found and re.fullmatch(r"[A-Z][A-Z &/]{2,50}:", line) and not STACK.match(line):
            section = "other"
            out.setdefault(section, []).append(line)
            continue
        if found:
            section, remainder = found
            line = remainder
        if line:
            line = re.sub(r"^([•·–—])(?=\w)", r"\1 ", line)
            if section == "projects":
                pair = re.split(r"\s{3,}", line, maxsplit=1)
                if len(pair) == 2 and not BULLET.match(line) and stack_like(pair[1]):
                    out[section].extend([pair[0], "Stack: " + pair[1]])
                    continue
            previous = out[section][-1] if out[section] else ""
            continuation = (section in ("projects", "experience") and not found and previous
                            and (ACTION.search(previous) or BULLET.match(previous))
                            and line[0].islower() and not STACK.match(line)
                            and not stack_like(line) and not line.startswith(("http", "www."))
                            and not previous.endswith((".", "!", "?", ":")))
            if continuation:
                out[section][-1] = previous[:-1] + line if previous.endswith("-") else previous + " " + line
            else:
                out[section].append(line)
    return out


def concrete(line):
    return bool(ACTION.search(line) and len(line.split()) >= 6 and not UNSUPPORTED.search(line))


STACK = re.compile(r"^(?:tech(?:nology)? stack|stack|technologies|tools(?: used)?)\s*:", re.I)
BULLET = re.compile(r"^\s*(?:[-•*·–—]|\(?\d+[.)])\s+")


def stack_like(line: str) -> bool:
    """A bare technology list, with or without a "Stack:" label.

    Résumés often put "Java, Spring Boot, React" on its own line. Treating it
    as a project title would detach the stack from the project, so require
    every comma item to be a known skill or a short label and no action verb.
    """
    if STACK.match(line):
        return True
    if ":" in line or ACTION.search(line) or line.startswith(("http", "www.")) or BULLET.match(line):
        return False
    if "," not in line:
        return False
    items = [part.strip(" .;") for part in line.split(",") if part.strip(" .;")]
    return len(items) >= 2 and all(skills_in(item) or len(item.split()) <= 2 for item in items)


def project_blocks(lines):
    blocks = []
    for line in lines:
        is_title = (len(line.split()) <= 10 and not line.endswith((".", ";"))
                    and not ACTION.search(line) and not stack_like(line)
                    and not BULLET.match(line) and not line.startswith("http"))
        if "|" in line and re.search(r"\b(?:19|20)\d{2}\b", line) and not BULLET.match(line):
            is_title = True
        if ":" in line and line.partition(":")[0].lower() in {label for labels in PROJECT_FIELDS.values() for label in labels}:
            is_title = False
        if not blocks or is_title:
            blocks.append({"title": line if is_title else "", "lines": []})
        blocks[-1]["lines"].append(line)
    return blocks


PROJECT_FIELDS = {
    "objective": ("objective", "goal"),
    "responsibilities": ("responsibilities", "my role"),
    "architecture": ("architecture", "design"),
    "implementation": ("implementation", "implementation details"),
    "achievements": ("achievements", "results", "impact"),
}

SOURCE_ORDER = {"summary": 0, "skills": 1, "achievements": 1, "education": 2,
                "projects": 3, "experience": 3, "other": 0}

LEVEL_LABELS = {0: "No evidence", 1: "Listed", 2: "Associated",
                3: "Demonstrated", 4: "Detailed evidence"}


def technologies(line: str) -> list[str]:
    """Read a technology line, keeping unfamiliar labels from an explicit list."""
    if STACK.match(line):
        return stack_skills(line)
    if stack_like(line):
        found = []
        for item in re.split(r"[,;|]|\s+and\s+", line, flags=re.I):
            value = item.strip(" .")
            if value:
                found.extend(skills_in(value) or [value])
        return distinct(found)
    return skills_in(line)


def has_portfolio_url(text: str) -> bool:
    pattern = (r"(?<![\w@./-])(?:https?://|www\.|(?=(?:github\.com|gitlab\.com|"
               r"linkedin\.com|behance\.net|leetcode\.com)/))[^\s<>]+")
    for candidate in re.finditer(pattern, text, re.I):
        url = candidate.group().rstrip(".,);]")
        try:
            parts = urlsplit(url if "://" in url else "https://" + url)
            host = (parts.hostname or "").lower().removeprefix("www.")
            if parts.username or parts.password or parts.port:
                continue
        except ValueError:
            continue
        path = parts.path.strip("/")
        if host == "linkedin.com":
            if re.fullmatch(r"in/[\w%-]+", path):
                return True
        elif host in {"github.com", "gitlab.com", "behance.net", "leetcode.com"}:
            if re.fullmatch(r"[\w-]+(?:/[\w./%-]+)?", path):
                return True
        elif re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", host) and (
            host.endswith((".github.io", ".gitlab.io")) or
            re.search(r"(?:portfolio|personal website)\s*[:|-]?\s*$", text[:candidate.start()], re.I)
        ):
            return True
    return False


def describe_project(block):
    lines = block["lines"]
    urls = [url.rstrip(".,)") for line in lines for url in re.findall(r"https?://[^\s<>]+", line)]
    repositories = [url for url in urls if re.match(r"https?://(?:www\.)?(?:github|gitlab)\.com/", url, re.I)]
    details = {key: [line for line in lines if line.partition(":")[0].strip().lower() in labels
                     and ":" in line] for key, labels in PROJECT_FIELDS.items()}
    return {
        **block, **details,
        "technologies": distinct([skill for line in lines for skill in technologies(line)]),
        "activities": [line for line in lines if concrete(line)],
        "metrics": [metric for line in lines for metric in measurements(line)],
        "dates": [line for line in lines if re.search(r"\b(?:19|20)\d{2}\b", line)],
        "repositories": repositories,
        "other_links": [url for url in urls if url not in repositories],
    }


def _evidence_level(best: dict, block: dict | None) -> int:
    """Evidence strength, not proficiency: 0 none, 1 listed, 2 associated,
    3 demonstrated, 4 demonstrated with a measurement or repository."""
    if best["points"] <= 0:
        return 0
    if best["points"] >= 1:
        if measurements(best["excerpt"] or "") or (block and any(
                re.search(r"https?://(?:www\.)?(?:github|gitlab)\.com/[\w-]+/[\w.-]+", line, re.I)
                for line in block["lines"])):
            return 4
        return 3
    if best["source"] in ("projects", "experience", "education", "achievements"):
        return 2
    return 1


def evaluate(skill, snapshot):
    alternatives = re.split(r"\s+or\s+", skill, flags=re.I)
    if len(alternatives) > 1 and snapshot["decisions"].get(skill, {}).get("kind") != "confirmed":
        choices = [evaluate(option, snapshot) for option in alternatives]
        best = max(choices, key=lambda row: (row["level"], row["points"]))
        return {**best, "skill": skill, "decision": snapshot["decisions"].get(skill, {}),
                "why": f"One alternative is sufficient. {best['why']}"}
    best = dict(points=0, excerpt="", source="", why="No matching skill evidence found.")
    best_rank = -1
    for section, lines in snapshot["sections"].items():
        for line in lines:
            if not mentions(skill, line) or UNSUPPORTED.search(line):
                continue
            supported = section in ("projects", "experience", "education") and concrete(line)
            points = 1 if supported else 0.5
            rank = SOURCE_ORDER.get(section, 0)
            # On equal evidence, prefer a project or experience line over a
            # bare skills list so the stack stays attached to its project.
            if (points, rank) > (best["points"], best_rank):
                best = dict(points=points, excerpt=line, source=section,
                            why="Named skill in a concrete activity." if supported else "Skill mentioned without a supporting activity.")
                best_rank = rank
    block = None
    if best["source"] == "projects":
        for candidate in project_blocks(snapshot["sections"]["projects"]):
            if best["excerpt"] in candidate["lines"]:
                block = candidate
                best["project"] = candidate["title"]
                if stack_like(best["excerpt"]):
                    best["why"] = "Listed in the project stack. Implementation of this skill is unverified."
                break
    decision = snapshot["decisions"].get(skill, {})
    if decision.get("kind") == "confirmed":
        best = dict(points=1, excerpt=decision["detail"], source="Student confirmation",
                    why="Student confirmed a concrete activity using this skill.")
        level, verification = 3, "student confirmed"
    else:
        level = _evidence_level(best, block)
        verification = "source text" if level else "none"
    return dict(skill=skill, decision=decision, level=level,
                level_label=LEVEL_LABELS[level], verification=verification, **best)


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
        if section == "projects":
            blocks = project_blocks(original)
            blocks.sort(key=lambda block: -sum(mentions(r["skill"], "\n".join(block["lines"])) for r in rows))
            ordered = [line for block in blocks for line in block["lines"]]
        else:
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
