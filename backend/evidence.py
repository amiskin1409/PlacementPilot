"""Deterministic extraction and evidence scoring.

The original Phase 1 review keeps its strict 1 / 0.5 / 0 model. The broader
catalogue lives in catalog.py and is shared with matching, roadmaps and jobs.
"""
import json
import re
import unicodedata
from urllib.parse import urlsplit

from .requirements_parser import parse_target
from .metrics import measurements
from .catalog import (
    TAXONOMY_VERSION, GROUP_LABELS, SKILLS, affirmative, canonical, distinct, mentions, normalise_skill_names, skill_group,
    skills_in, skill_identity, stack_skills,
)

SECTIONS = {
    "summary": ["summary", "professional summary", "profile", "career objective", "objective"],
    "coursework": ["coursework", "relevant coursework", "academic coursework"],
    "education": [
        "education", "academic qualifications", "educational qualifications",
        "academics",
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
        "achievements", "awards", "awards & achievements",
        "honors & awards", "honours & awards", "accomplishments",
        "positions of responsibility", "extra-curricular", "extracurricular",
        "publications", "volunteer experience",
    ],
    "certifications": [
        "certifications", "certification", "certificates", "certificate",
        "licenses & certifications", "licenses and certifications",
        "certifications & awards", "certifications and awards",
        "certifications & training", "certifications and training",
    ],
}

# Longest alias first so "work experience" is not read as "experience" plus
# stray text. This matters when a PDF puts the heading and content on one line.
HEADINGS = sorted(
    ((alias, key) for key, variants in SECTIONS.items() for alias in variants),
    key=lambda item: len(item[0]),
    reverse=True,
)
ACTION = re.compile(r"\b(built|created|designed|implemented|developed|wrote|tested|deployed|integrated|maintained|optimized|automated|queried|used|engineered|evaluated|performed|trained|tuned|modelled|modeled|refactored)\b", re.I)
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


def normalized_list(content):
    return ", ".join(normalise_skill_names(re.split(r"[,;]", content)))


def reviewed_skill_lines(lines):
    """Deduplicate explicit skill items across edited lines, retaining labels and order."""
    seen = set()
    cleaned = []
    for line in lines:
        label, sep, items = line.partition(":")
        values = normalise_skill_names(re.split(r"[,;]", items if sep else line))
        fresh = [value for value in values if value.casefold() not in seen]
        if fresh:
            seen.update(value.casefold() for value in fresh)
            cleaned.append((label + ": " if sep else "") + ", ".join(fresh))
    return cleaned


def resume_sections(raw):
    out = {k: [] for k in ["header", *SECTIONS]}
    section = "header"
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
                title, description = project_heading(line)
                if description:
                    out[section].append(title)
                    line = description
                pair = re.split(r"\s{3,}", line, maxsplit=1)
                if len(pair) == 2 and not BULLET.match(line) and stack_like(pair[1]):
                    out[section].extend([pair[0], "Stack: " + normalized_list(pair[1])])
                    continue
            if section == "skills" or (section == "projects" and STACK.match(line)):
                label, sep, content = line.partition(":")
                line = label + ": " + normalized_list(content) if sep else normalized_list(line)
            previous = out[section][-1] if out[section] else ""
            continuation = (section in ("projects", "experience") and not found and previous
                            and (ACTION.search(previous) or BULLET.match(previous))
                            and (line[0].islower() or (previous.endswith(",") and not project_heading(line)[0]))
                            and not STACK.match(line)
                            and not stack_like(line) and not line.startswith(("http", "www."))
                            and not previous.endswith((".", "!", "?", ":")))
            if continuation:
                out[section][-1] = previous[:-1] + line if previous.endswith("-") else previous + " " + line
            else:
                out[section].append(line)
    _redistribute_academic(out)
    return out


def concrete(line):
    claim = affirmative(line)
    return bool(ACTION.search(claim) and len(claim.split()) >= 4)


STACK = re.compile(r"^(?:tech(?:nology)? stack|stack|technologies|tools(?: used)?)\s*:", re.I)
BULLET = re.compile(r"^\s*(?:[-•*·–—]|\(?\d+[.)])\s+")


def stack_like(line: str) -> bool:
    """A bare technology list, with or without a "Stack:" label.

    Résumés often put "Java, Spring Boot, React" on its own line. Treating it
    as a project title would detach the stack from the project, so require
    an identifiable technology in the list as well as short items and no action verb.
    """
    if STACK.match(line):
        return True
    if ":" in line or ACTION.search(line) or line.startswith(("http", "www.")) or BULLET.match(line):
        return False
    if "," not in line:
        return False
    items = [part.strip(" .;") for part in line.split(",") if part.strip(" .;")]
    return (len(items) >= 2 and any(canonical(item) in SKILLS for item in items)
            and all(skills_in(item) or len(item.split()) <= 2 for item in items))


PROJECT_LABELS = {"stack", "technologies", "github", "gitlab", "repository", "repo",
                  "portfolio", "link", "demo", "website", "code", "source code"}


def project_heading(line):
    """Read a display title without changing stored line indices used by approvals."""
    name = re.sub(r"^\(?\d+[.)]\s+", "", line.strip())
    if not name or BULLET.match(name) or STACK.match(name) or re.match(r"(?:https?://|www\.|[\w.-]+\.[a-z]{2,}(?:/|$))", name, re.I):
        return "", ""
    label = name.partition(":")[0].casefold()
    if ":" in name and (label in PROJECT_LABELS or any(label in group for group in PROJECT_FIELDS.values())):
        return "", ""
    parts = re.split(r"\s+[-–—]\s+|:\s+", name, maxsplit=1)
    description = ""
    if len(parts) == 2 and (ACTION.search(parts[1]) or parts[1].endswith(".") or len(parts[1].split()) >= 5
                            or re.match(r"(?:an?|the)\s", parts[1], re.I)):
        name, description = parts
    if "|" in name and re.search(r"\b(?:19|20)\d{2}\b", name):
        return name, description
    if "|" in name:
        head, tail = [p.strip() for p in name.split("|", 1)]
        if head and not head.endswith((".", ";", ":")) and "," not in head and len(head.split()) <= 10 and (stack_like(tail) or skills_in(tail)):
            return head, description
    paren = re.match(r"^(.+?)\s*\(([^()]+)\)\s*$", name)
    if paren:
        head, inside = paren.group(1).strip(), paren.group(2).strip()
        if head and not head.endswith((".", ";", ":")) and "," not in head and len(head.split()) <= 10 and (stack_like(inside) or skills_in(inside)):
            return head, description
    if (len(name.split()) > 10 or name.endswith((".", ";", ":")) or "," in name or ACTION.search(name)
            or stack_like(name) or re.match(r"(?:I|We|This|The system|It|and|with|using)\b", name, re.I)
            or re.search(r"\b(?:was|were|provides|handles|supports|allows|enables)\b", name, re.I)):
        return "", ""
    return name, description


def project_blocks(lines):
    blocks = []
    for line in lines:
        title, _ = project_heading(line)
        if not blocks or title:
            blocks.append({"title": title, "lines": []})
        blocks[-1]["lines"].append(line)
    return blocks


PROJECT_FIELDS = {
    "objective": ("objective", "goal"),
    "responsibilities": ("responsibilities", "my role"),
    "architecture": ("architecture", "design"),
    "implementation": ("implementation", "implementation details"),
    "achievements": ("achievements", "results", "impact"),
}

SOURCE_ORDER = {"coursework": 2, "summary": 0, "skills": 1, "achievements": 1, "certifications": 1,
                "education": 2, "projects": 3, "experience": 3, "other": 0}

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
                found.extend(skills_in(value) or ([canonical(value)] if canonical(value) in SKILLS else []))
        return distinct(found)
    return skills_in(line)


CODE_HOSTS = {"github.com", "gitlab.com", "bitbucket.org"}
SERVICE_PATHS = {"login", "signup", "settings", "features", "explore", "topics", "search",
                 "pricing", "marketplace", "about", "help", "users", "dashboard", "site"}


def profile_links(text):
    pattern = r"(?<![\w@./-])(?:https?://|www\.|(?=(?:[\w-]+\.)+[a-z]{2,}\b))[^\s<>]+"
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
        if host in CODE_HOSTS:
            owner, separator, _ = path.partition("/")
            if owner.lower() not in SERVICE_PATHS and re.fullmatch(r"[\w-]+(?:/[\w.%-]+)*", path):
                yield url, "repository" if separator else "profile"
        elif host == "linkedin.com":
            if re.fullmatch(r"in/[\w%-]+", path):
                yield url, "profile"
        elif host in {"behance.net", "leetcode.com"}:
            if re.fullmatch(r"[\w-]+(?:/[\w./%-]+)?", path):
                yield url, "profile"
        elif re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", host) and (
            host.endswith((".github.io", ".gitlab.io")) or
            re.search(r"\b(?:portfolio|personal website)[ \t]*[:|-]?[ \t]*$", text[:candidate.start()], re.I)
        ):
            yield url, "portfolio"


def has_portfolio_url(text: str) -> bool:
    return any(profile_links(text))


def describe_project(block):
    lines = block["lines"]
    urls = [url.rstrip(".,)") for line in lines for url in re.findall(r"https?://[^\s<>]+", line)]
    repositories = [url for line in lines for url, kind in profile_links(line) if kind == "repository"]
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
                kind == "repository" for line in block["lines"] for _, kind in profile_links(line))):
            return 4
        return 3
    if best["source"] in ("projects", "experience", "education", "achievements"):
        return 2
    return 1


# Each concept needs an explicit action/object relationship within one clause.
CONCEPTS = {name: re.compile(pattern, re.I) for name, pattern in {
    "Algorithms": r"\b(?:binary search|merge sort|quicksort|dynamic programming|shortest[- ]path|breadth[- ]first search|depth[- ]first search)\b",
    "Model Training": r"\b(?:trained|fitted)\s+(?:(?:a|an|the|machine learning|predictive|classification|regression|neural)\s+){0,4}(?:models?|classifiers?|networks?)\b",
    "Machine Learning": r"\bsupervised machine learning\b",
    "Database Design": r"\b(?:design\w*|engineer\w*|model\w*|creat\w*)\b.{0,45}\b(?:schemas?|relational models?)\b",
    "Query Optimization": r"\b(?:optimi[sz]\w*|tun(?:e|ed|ing))\b.{0,60}\bquer(?:y|ies)\b|\bquery tuning\b",
    "Model Evaluation": r"\b(?:evaluat\w*|assess\w*|benchmark\w*)\b.{0,45}\b(?:models?|classifiers?)\b|\b(?:precision|recall|f1[- ]score|roc[- ]auc)\b.{0,40}\b(?:recall|f1[- ]score|roc[- ]auc)\b",
    "Data Visualization": r"\b(?:dashboard|chart|plot)s?\b.{0,50}\bvisuali[sz]\w*|\bvisuali[sz]\w*\b.{0,45}\b(?:data|trends|charts|dashboards)\b",
    "API Design": r"\bdesign\w*\b.{0,35}\b(?:apis?|endpoints?)\b",
    "Transactions": r"\b(?:commit and rollback|rollback and commit|transaction isolation|acid compliance)\b",
}.items()}


def evidence_terms(line):
    terms = set(skills_in(line))
    for clause in re.split(r"[;\n]|(?<=[.!?])\s+", affirmative(line)):
        terms.update(skill for skill, pattern in CONCEPTS.items() if pattern.search(clause))
    return terms


def implemented(skill, line):
    claim = affirmative(line)
    if STACK.match(line):
        return False
    if skill == "Algorithms":
        # Applying a library or mentioning an algorithm in another activity is
        # weaker than implementing/designing a particular procedure.
        return bool(re.search(
            r"\b(?:implemented|designed|wrote|optimized|developed|built)\s+"
            r"(?:(?:a|an|the|custom|new|iterative|recursive|graph|sorting|search)\s+){0,4}"
            r"(?:algorithms?|binary search|merge sort|quicksort|dynamic programming|shortest[- ]path|"
            r"breadth[- ]first search|depth[- ]first search)\b", claim, re.I))
    words = set(re.findall(r"\b[\w+#]+\b", claim.casefold()))
    return len(words) >= 4 and concrete(line)



def evidence_index(snapshot):
    index = {}
    for section, lines in snapshot["sections"].items():
        if section == "header":
            continue
        for line in lines:
            for term in evidence_terms(line):
                index.setdefault(term, []).append((section, line))
    return index


def evaluate(skill, snapshot):
    alternatives = re.split(r"\s+or\s+", skill, flags=re.I)
    if len(alternatives) > 1 and snapshot["decisions"].get(skill, {}).get("kind") != "confirmed":
        choices = [evaluate(option, snapshot) for option in alternatives]
        best = max(choices, key=lambda row: (row["level"], row["points"]))
        return {**best, "matched_option": best["skill"], "skill": skill, "decision": snapshot["decisions"].get(skill, {}),
                "why": f"One alternative is sufficient. {best['why']}"}
    best = dict(points=0, excerpt="", source="", why="No matching skill evidence found.")
    best_rank = -1
    index = snapshot.get("_evidence_index")
    if index is None:
        index = evidence_index(snapshot)
    candidates = index.get(canonical(skill), [])
    if skill_identity(skill)["status"] == "provisional":
        candidates = [(section, line) for section, lines in snapshot["sections"].items()
                      for line in lines if section != "header" and mentions(skill, line)]
    for section, line in candidates:
        supported = section in ("projects", "experience", "education") and implemented(skill, line)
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
                evidence_state=("missing" if not level else "demonstrated" if level >= 3 else
                                "academic" if best["source"] in ("education", "coursework") else
                                "associated" if best["source"] in ("projects", "experience") else "listed"),
                level_label=LEVEL_LABELS[level], verification=verification, **best)


def report(s):
    result = {}
    for group in ["required", "preferred"]:
        rows = [evaluate(skill, s) for skill in s["target"][group]]
        result[group] = rows
        result[group + "_score"] = round(100 * sum(r["points"] for r in rows) / len(rows), 1) if rows else None
    return result


def proposals(s, report_data=None):
    from . import tailor
    from .grounded_wording import wording
    items = []
    report_data = report_data if report_data is not None else report(s)
    rows = report_data["required"]
    for row in rows:
        if row["decision"].get("kind") == "confirmed":
            items.append(dict(key="fact:" + row["skill"], label="Add confirmed evidence", before="", after=row["excerpt"]))
    # Relevant project and skill ordering is deterministic and evidence-based.
    # The keys stay in the established ``order:`` namespace so existing
    # approvals and the target-scoped PDF keep working.
    items.extend(tailor.extra_proposals(
        s, rows=report_data["required"] + report_data["preferred"],
        required=s["target"]["required"], preferred=s["target"]["preferred"]))
    for i, line in enumerate(s["sections"].get("projects", [])):
        cleaner = wording(line)
        if cleaner != line and (ACTION.search(line) or line.startswith("I ")):
            items.append(dict(key=f"bullet:{i}", label="Tighten project bullet", before=line, after=cleaner))
    for skill in s["target"]["preferred"]:
        d = s["decisions"].get(skill, {})
        if skill not in s["target"]["required"] and d.get("kind") == "confirmed":
            items.append(dict(key="fact:" + skill, label="Add confirmed evidence", before="", after=d["detail"]))
    return items


def has_coaching_placeholder(sections):
    pattern = r"\[(?:action verb|trim to one line|your result\b[^\]]*|add a measurable result)\]"
    return any(re.search(pattern, line, re.I) for lines in sections.values() for line in lines)


def version(s, items=None):
    sections = {k: list(v) for k, v in s["sections"].items()}
    approved = set(s.get("approved", []))
    items = list(items if items is not None else proposals(s))
    source_blocks = project_blocks(sections.get("projects", []))
    edited = sections.get("projects", [])
    for item in items:
        if item["key"] in approved and item["key"].startswith("bullet:"):
            index = int(item["key"].split(":")[1])
            if 0 <= index < len(edited) and edited[index] == item["before"]:
                edited[index] = item["after"]
    for item in items:
        if item["key"] not in approved:
            continue
        key, suffix = item["key"].split(":", 1)
        if item["key"] == "order:projects":
            blocks = []
            start = 0
            for block in source_blocks:
                end = start + len(block["lines"])
                blocks.append(edited[start:end])
                start = end
            sections["projects"] = [line for index in item["indices"] for line in blocks[index]]
        elif key in ("order", "dedupe"):
            sections[suffix] = item["after"].splitlines()
        elif key != "bullet":
            sections.setdefault("confirmed evidence", []).append(item["after"])
    return sections


# ---------------------------------------------------------------------------
# Structured profile details
#
# The section splitter is deliberately conservative. These helpers add a
# second, semantic pass: academic lines are grouped by institution, credentials
# stay out of education, and skills keep their evidence level (listed, project
# stack, or demonstrated in a concrete activity).
# ---------------------------------------------------------------------------

INSTITUTION = re.compile(
    r"\b(?:institute|university|college|school|academy|polytechnic|iit|nit|iiit|bits)\b",
    re.I,
)
DEGREE = re.compile(
    r"\b(?:bachelor(?:'?s)?|master(?:'?s)?|b\.?\s?tech|m\.?\s?tech|"
    r"b\.?\s?sc|m\.?\s?sc|bca|mca|mba|ph\.?\s?d|diploma|intermediate|"
    r"higher secondary|class\s+(?:x|xi|xii)|1[02]th)\b",
    re.I,
)
DEGREE_SHORT = re.compile(r"\b(?:B\.?\s?E\.?|M\.?\s?E\.?|B\.?\s?Tech\.?|M\.?\s?Tech\.?)\b")
SCORE = re.compile(
    r"\b(?:cgpa|sgpa|gpa|percentage)\b"
    r"|(?<![\d.])\d{1,2}(?:\.\d+)?\s*/\s*(?:10|4)(?![\d.])"
    r"|\b\d{1,3}(?:\.\d+)?\s*%",
    re.I,
)
MONTH_YEAR = r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(?:19|20)\d{2}"
DATE_RANGE = re.compile(rf"\b{MONTH_YEAR}\b(?:\s*(?:-|–|—|to)\s*(?:{MONTH_YEAR}|present|current)\b)?", re.I)
CERT_WORD = re.compile(
    r"\b(?:certified|certificate|certification|credential|specialization|"
    r"nanodegree|course completion)\b",
    re.I,
)
CERT_ISSUER = re.compile(
    r"\b(?:Coursera|Udemy|NPTEL|edX|Google|Microsoft|Amazon|AWS|IBM|Oracle|"
    r"Meta|Cisco|Forage|HackerRank|freeCodeCamp|Infosys|TCS|Wipro|Accenture|"
    r"Simplilearn|Great Learning|Scaler|upGrad)\b",
    re.I,
)
CERT_DELIM = re.compile(r"\s*[|•·]\s*|\s+[–—]\s+|\s+-\s+")
COURSEWORK_LABEL = re.compile(r"^(?:relevant\s+)?coursework\s*[:\-–—]\s*(.*)$", re.I)
LOCATION = re.compile(r"^[A-Z][A-Za-z.'-]+(?:\s+[A-Z][A-Za-z.'-]+)*,\s*[A-Z][A-Za-z.' -]+$")
CS_SUBJECTS = {
    "data structures", "data structure", "algorithms", "algorithm", "dsa",
    "object oriented programming", "object-oriented programming", "oop",
    "operating systems", "operating system", "os",
    "database management systems", "database management system", "dbms",
    "computer networks", "networking", "networks", "software engineering",
    "theory of computation", "discrete mathematics", "linear algebra",
    "calculus", "probability", "statistics", "machine learning",
    "artificial intelligence", "compiler design", "digital logic",
    "microprocessors", "computer architecture", "data science",
    "web development", "cloud computing", "cyber security",
}


def _is_institution(line: str) -> bool:
    return bool(INSTITUTION.search(line)) and not BULLET.match(line)


def _is_degree(line: str) -> bool:
    return bool(DEGREE.search(line) or DEGREE_SHORT.search(line))


def _is_score(line: str) -> bool:
    return bool(SCORE.search(line))


def _is_academic(line: str, allow_institution: bool = True) -> bool:
    if CERT_WORD.search(line) and not (_is_degree(line) or _is_score(line)):
        return False
    return _is_degree(line) or _is_score(line) or (allow_institution and _is_institution(line))


def _redistribute_academic(out: dict) -> None:
    """Move degree/CGPA lines out of credentials and achievements.

    Some PDFs export a degree and CGPA after the certifications block. They are
    still education facts, so they belong with the institution rather than
    under certificates. Certificates themselves are left untouched.
    """
    education = out.setdefault("education", [])
    for key in ("certifications", "achievements", "other"):
        keep = []
        for line in out.get(key, []):
            allow_institution = key == "certifications"
            if _is_academic(line, allow_institution=allow_institution):
                education.append(line)
            else:
                keep.append(line)
        out[key] = keep


def _segments(line: str) -> list[str]:
    return [part.strip() for part in re.split(r"\s{3,}|\s*[|·•]\s*|\s+[–—]\s+(?!present\b|current\b|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|\d{4})", line, flags=re.I) if part.strip()]


def _is_subject(value: str) -> bool:
    text = value.strip(" .;:").casefold()
    return text in CS_SUBJECTS


def _coursework_items(line: str) -> list[str] | None:
    match = COURSEWORK_LABEL.match(line.strip())
    if match:
        content = match.group(1)
        return [part.strip() for part in re.split(r"[,;|]", content) if part.strip()]
    parts = [part.strip() for part in re.split(r"[,;|]", line) if part.strip()]
    if len(parts) >= 2 and all(_is_subject(part) for part in parts):
        return parts
    return None


def _new_education() -> dict:
    return {
        "institution": "", "degree": "", "dates": "", "location": "",
        "score": "", "coursework": [], "details": [], "lines": [],
    }


def _assign_education(entry: dict, line: str) -> None:
    if not line:
        return
    if line not in entry["lines"]:
        entry["lines"].append(line)
    coursework = _coursework_items(line)
    if coursework is not None:
        entry["coursework"].extend(item for item in coursework if item not in entry["coursework"])
    elif _is_degree(line):
        entry["degree"] = line if not entry["degree"] else entry["degree"] + "; " + line
    elif _is_score(line):
        entry["score"] = line if not entry["score"] else entry["score"] + "; " + line
    elif DATE_RANGE.fullmatch(line.strip()) or (DATE_RANGE.search(line) and len(line.split()) <= 4):
        entry["dates"] = line
    elif LOCATION.fullmatch(line.strip()):
        entry["location"] = line.strip()
    elif not _is_institution(line):
        entry["details"].append(line)


def _merge_orphan_education(entries: list[dict]) -> list[dict]:
    housed = [entry for entry in entries if entry["institution"]]
    if not housed:
        return entries
    for entry in entries:
        if entry["institution"]:
            continue
        target = housed[0]
        for key in ("degree", "dates", "location", "score"):
            if entry[key]:
                target[key] = (target[key] + "; " if target[key] else "") + entry[key]
        for key in ("coursework", "details", "lines"):
            for value in entry[key]:
                if value not in target[key]:
                    target[key].append(value)
    return [entry for entry in entries if entry["institution"] or not housed]


def education_entries(lines: list[str]) -> list[dict]:
    entries: list[dict] = []
    current = None
    for raw in lines or []:
        line = str(raw).strip()
        if not line:
            continue
        pieces = _segments(line)
        institution = next((piece for piece in pieces if _is_institution(piece)), "")
        if institution:
            if (current is None
                    or (current["institution"] and institution.casefold() != current["institution"].casefold())):
                current = _new_education()
                entries.append(current)
            current["institution"] = institution
            if line not in current["lines"]:
                current["lines"].append(line)
            pieces = [piece for piece in pieces if piece != institution]
        elif current is None:
            current = _new_education()
            entries.append(current)
        for piece in pieces:
            _assign_education(current, piece)
    entries = _merge_orphan_education(entries)
    for entry in entries:
        entry["coursework"] = distinct(entry["coursework"])
        entry["degree"] = entry["degree"].strip(" ;")
    return [entry for entry in entries if any(entry.values())]


def certification_entries(lines: list[str]) -> list[dict]:
    found: list[dict] = []
    seen: set[str] = set()
    for raw in lines or []:
        line = str(raw).strip().strip("•·-–— ")
        metadata = re.match(r"^(?:issued by|issuer\s*:)\s*(.+)$", line, re.I)
        if metadata and found:
            value = metadata.group(1)
            date = DATE_RANGE.search(value)
            found[-1]["date"] = date.group() if date else found[-1]["date"]
            found[-1]["issuer"] = value[:date.start()].strip(" ·|,-") if date else value
            continue
        if not line or (_is_academic(line) and not CERT_WORD.search(line)):
            continue
        parts = [part.strip() for part in CERT_DELIM.split(line) if part.strip()]
        date = DATE_RANGE.search(line)
        issued = date.group() if date else ""
        title = parts[0] if parts else line
        issuer = ""
        for part in parts[1:]:
            if DATE_RANGE.fullmatch(part.strip()):
                continue
            if part != title:
                issuer = part
                break
        if not issuer:
            match = CERT_ISSUER.search(line)
            if match:
                issuer = match.group()
        if issued:
            title = re.sub(r"[\s,|·–—-]*" + re.escape(issued) + r"\s*$", "", title).strip(" ,|·-–—")
            issuer = re.sub(r"[\s,|·–—-]*" + re.escape(issued) + r"\s*$", "", issuer).strip(" ,|·-–—")
        title = title or line
        key = title.casefold()
        if key in seen:
            continue
        seen.add(key)
        found.append({"title": title, "issuer": issuer, "date": issued, "raw": line})
    return found


def skill_inventory(sections: dict) -> dict:
    listed: list[str] = []
    project: list[str] = []
    demonstrated: list[str] = []
    for line in sections.get("skills", []) or []:
        listed.extend(technologies(str(line)))
    for block in project_blocks(sections.get("projects", []) or []):
        for line in block["lines"]:
            if stack_like(line) or STACK.match(line):
                project.extend(technologies(line))
            if concrete(line) and not stack_like(line) and not STACK.match(line):
                demonstrated.extend(sorted(evidence_terms(line), key=str.casefold))
    for line in sections.get("experience", []) or []:
        if concrete(str(line)):
            demonstrated.extend(sorted(evidence_terms(str(line)), key=str.casefold))
    lists = {
        "listed": normalise_skill_names(listed),
        "project": normalise_skill_names(project),
        "demonstrated": normalise_skill_names(demonstrated),
    }
    groups = {key: [] for key in GROUP_LABELS}
    for skill in distinct([*lists["listed"], *lists["project"], *lists["demonstrated"]]):
        groups.setdefault(skill_group(skill), []).append(skill)
    lists["groups"] = groups
    lists["all"] = distinct([value for key in ("listed", "project", "demonstrated")
                             for value in lists[key]])
    return lists


def summary_suggestion(sections: dict) -> dict | None:
    """Ask the configured provider for a summary built only from read facts.

    The result is a suggestion, never a saved fact. Without a provider the
    caller gets ``None`` and the interface keeps the empty state.
    """
    if any(str(line).strip() and not _is_header_line(str(line))
           for line in sections.get("summary", []) or []):
        return {"text": "", "label": "A summary already exists. Edit it instead.",
                "requires_approval": True, "provider": "rules"}
    from . import llm
    if not llm.settings()["enabled"]:
        return None
    from .grounded_wording import DIRECTIVE
    candidates = []
    for section in ("projects", "experience", "education", "certifications", "skills"):
        for line in sections.get(section, []):
            if (not 5 <= len(line.strip()) <= 240 or DIRECTIVE.search(line) or
                    CONTACT_LINE.search(line) or has_coaching_placeholder({section:[line]})):
                continue
            candidates.append((section, line.strip()))
            if len(candidates) >= 16:
                break
        if len(candidates) >= 16:
            break
    if not candidates:
        return None
    descriptors = json.dumps([
        {"index": index, "section": category, "words": len(line.split())}
        for index, (category, line) in enumerate(candidates)
    ])
    prompts = [
        (
            "Select one or two diverse source statements for a short resume summary. "
            f"You may only choose integer indices from 0 to {len(candidates) - 1} "
            "from the supplied descriptors. Return only JSON {\"edits\": [indices]}. "
            "Choose at least one and at most two distinct indices; never invent text."
        ),
        (
            f"Choose 1 integer index from 0 to {len(candidates) - 1} for a short resume summary. "
            "Return only JSON {\"edits\": [0]} with no extra keys."
        ),
    ]
    for prompt in prompts:
        data = llm.chat_json(prompt, descriptors, task="summary", schema=llm.IndexChoices.model_json_schema())
        try:
            selected = llm.IndexChoices.model_validate(data).edits
        except ValueError:
            continue
        if 1 <= len(selected) <= 2 and len(set(selected)) == len(selected) and all(0 <= i < len(candidates) for i in selected):
            return {
                "text": " ".join(candidates[i][1] for i in selected),
                "sources": [candidates[i] for i in selected],
                "label": "AI suggestion — selected from reviewed lines.",
                "requires_approval": True,
                "provider": "llm",
            }
    return None


CONTACT_LINE = re.compile(
    r"@|https?://|www\.|\+?\d[\d\s().-]{8,}\d|linkedin|github|gitlab", re.I
)


def _is_header_line(line: str) -> bool:
    """Names, email addresses and phone numbers are a header, not a summary."""
    text = line.strip()
    if CONTACT_LINE.search(text):
        return True
    return len(text.split()) <= 3 and not re.search(r"[.!?]", text)


def profile_details(sections: dict) -> dict:
    sections = {key: [str(line) for line in (value or []) if str(line).strip()]
                for key, value in (sections or {}).items()}
    education = education_entries(sections.get("education", []))
    coursework = [item.strip() for line in sections.get("coursework", []) for item in re.split(r"[,;]", line) if item.strip()]
    if len(education) == 1 and coursework:
        education[0]["coursework"] = list(dict.fromkeys([*education[0]["coursework"], *coursework]))
    cert_lines = list(sections.get("certifications", []))
    cert_lines.extend(line for line in sections.get("achievements", []) if CERT_WORD.search(line))
    certifications = certification_entries(cert_lines)
    inventory = skill_inventory(sections)
    summary_lines = sections.get("summary", [])
    header_lines = sections.get("header", [line for line in summary_lines if _is_header_line(line)])
    summary_body = [line for line in summary_lines if line not in header_lines]
    experience_lines = sections.get("experience", [])
    blocks = project_blocks(sections.get("projects", []))
    return {
        "catalogue_version": TAXONOMY_VERSION,
        "education": education,
        "certifications": certifications,
        "coursework": list(dict.fromkeys([*coursework, *(item for entry in education for item in entry["coursework"])])),
        "skills": inventory["groups"],
        "skill_evidence": {
            "listed": inventory["listed"],
            "project": inventory["project"],
            "demonstrated": inventory["demonstrated"],
        },
        "normalized_skills": inventory["all"],
        "projects": [
            {"title": block["title"] or "Untitled project",
             "technologies": describe_project(block)["technologies"]}
            for block in blocks
        ],
        "summary": {
            "present": bool(summary_body),
            "lines": summary_body,
            "header": header_lines,
            "suggestion": None,
            "suggestion_requires_approval": True,
            "empty_message": "" if summary_body else
            "No professional summary was found. Add one only if you can support it with your own work.",
        },
        "experience": {
            "present": bool(experience_lines),
            "lines": experience_lines,
            "empty_message": "" if experience_lines else
            "No professional experience listed. Academic projects are kept separate and are not employment.",
        },
    }
