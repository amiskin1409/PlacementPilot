"""Shared skill catalogue, aliases and role packs.

This module is intentionally dependency-free so it can be imported by the
evidence engine, the matching engine and the roadmap generator without any
circular imports.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")

# Canonical skill name -> accepted aliases. Aliases are matched on word
# boundaries, so "java" never matches inside "javascript".
SKILLS: dict[str, list[str]] = {
    "Java": ["java", "core java"],
    "Python": ["python", "python3"],
    "JavaScript": ["javascript", "ecmascript"],
    "TypeScript": ["typescript"],
    "C++": ["c++", "cpp"],
    "C": ["c programming", "c language"],
    "C#": ["c#", "csharp"],
    "Go": ["golang", "go language"],
    "Ruby": ["ruby"],
    "PHP": ["php"],
    "Kotlin": ["kotlin"],
    "Rust": ["rust"],
    "SQL": ["sql", "structured query language"],
    "PostgreSQL": ["postgres", "postgresql", "psql"],
    "MySQL": ["mysql"],
    "SQLite": ["sqlite", "sqlite3"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "Spring Boot": ["spring boot", "springboot"],
    "Spring": ["spring framework", "spring mvc"],
    "Hibernate": ["hibernate"],
    "JPA": ["jpa", "java persistence api"],
    "REST APIs": ["rest api", "rest apis", "restful api", "restful apis", "rest endpoint", "rest endpoints", "restful service"],
    "GraphQL": ["graphql"],
    "Node.js": ["node.js", "nodejs"],
    "Express": ["express.js", "expressjs"],
    "React": ["react.js", "reactjs", "react"],
    "Next.js": ["next.js", "nextjs"],
    "Vue": ["vue.js", "vuejs", "vue"],
    "Angular": ["angular", "angularjs"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Bootstrap": ["bootstrap"],
    "Redux": ["redux"],
    "Git": ["git", "github", "gitlab", "version control"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "GCP": ["gcp", "google cloud"],
    "Linux": ["linux", "unix", "shell scripting", "bash"],
    "CI/CD": ["ci/cd", "continuous integration", "github actions", "jenkins"],
    "JUnit": ["junit", "junit5", "junit 5"],
    "Maven": ["maven"],
    "Gradle": ["gradle"],
    "Postman": ["postman"],
    "Data Structures": ["data structures", "data structure", "dsa"],
    "Algorithms": ["algorithms", "algorithm", "algorithmic"],
    "OOP": ["oop", "oops", "object oriented", "object-oriented"],
    "DBMS": ["dbms", "database management"],
    "Operating Systems": ["operating systems", "operating system"],
    "Computer Networks": ["computer networks", "computer network", "networking"],
    "System Design": ["system design", "distributed systems", "scalability", "high level design", "low level design", "hld", "lld"],
    "Machine Learning": ["machine learning", "scikit-learn", "sklearn"],
    "Deep Learning": ["deep learning", "neural networks", "tensorflow", "pytorch"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Excel": ["excel", "ms excel", "spreadsheets"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Data Visualization": ["data visualization", "data visualisation", "matplotlib", "seaborn"],
    "Statistics": ["statistics", "probability"],
    "Communication": ["communication", "presentations", "stakeholder"],
    "Problem Solving": ["problem solving", "analytical thinking"],
    "Teamwork": ["teamwork", "collaboration"],
    "Agile": ["agile", "scrum"],
    "Testing": ["unit testing", "test automation", "pytest", "software testing"],
    "Selenium": ["selenium", "selenium webdriver"],
    "Terraform": ["terraform", "infrastructure as code"],
    "Debugging": ["debugging", "troubleshooting"],
    "Data Engineering": ["etl", "data pipeline", "data warehouse"],
    "Spark": ["apache spark", "pyspark", "spark"],
    "Kafka": ["kafka"],
    "Microservices": ["microservices", "microservice"],
    "Firebase": ["firebase"],
    "Figma": ["figma"],
    "UI/UX": ["ui/ux", "user experience", "user interface"],
    "Competitive Programming": ["competitive programming", "codeforces", "leetcode"],
    "Open Source": ["open source"],
}

# Target skill -> {evidence skill: partial credit}. Used for the *insights*
# score only; the original evidence review keeps its strict 1 / 0.5 / 0 model.
RELATED: dict[str, dict[str, float]] = {
    "Spring Boot": {"Java": 0.35, "REST APIs": 0.25},
    "Spring": {"Java": 0.3},
    "Hibernate": {"Java": 0.35, "SQL": 0.2},
    "JPA": {"Java": 0.35, "Hibernate": 0.3},
    "PostgreSQL": {"SQL": 0.5},
    "MySQL": {"SQL": 0.5},
    "SQLite": {"SQL": 0.45},
    "MongoDB": {"DBMS": 0.3},
    "TypeScript": {"JavaScript": 0.4},
    "React": {"JavaScript": 0.35, "HTML": 0.15, "CSS": 0.15},
    "Next.js": {"React": 0.5, "JavaScript": 0.2},
    "Vue": {"JavaScript": 0.35, "HTML": 0.15, "CSS": 0.15},
    "Angular": {"TypeScript": 0.35, "JavaScript": 0.2, "HTML": 0.1},
    "Node.js": {"JavaScript": 0.45},
    "Express": {"Node.js": 0.4, "JavaScript": 0.2, "REST APIs": 0.2},
    "REST APIs": {"Node.js": 0.15, "Spring Boot": 0.15},
    "Docker": {"Linux": 0.15},
    "Kubernetes": {"Docker": 0.35, "Linux": 0.15},
    "CI/CD": {"Git": 0.2, "Docker": 0.15},
    "JUnit": {"Java": 0.3, "Testing": 0.3},
    "Maven": {"Java": 0.2},
    "Gradle": {"Java": 0.2},
    "Pandas": {"Python": 0.35, "Data Analysis": 0.3},
    "NumPy": {"Python": 0.35},
    "Machine Learning": {"Python": 0.2, "Statistics": 0.2, "Data Analysis": 0.15},
    "Deep Learning": {"Machine Learning": 0.4, "Python": 0.15},
    "Power BI": {"Data Analysis": 0.3, "SQL": 0.15, "Data Visualization": 0.3},
    "Tableau": {"Data Analysis": 0.3, "Data Visualization": 0.4},
    "Data Visualization": {"Data Analysis": 0.3},
    "Spark": {"Python": 0.15, "Data Engineering": 0.3, "SQL": 0.2},
    "Kafka": {"Data Engineering": 0.3},
    "Microservices": {"REST APIs": 0.25, "Docker": 0.15, "System Design": 0.2},
    "System Design": {"DBMS": 0.15, "Operating Systems": 0.15, "Computer Networks": 0.15},
    "Data Structures": {"Problem Solving": 0.2},
    "Algorithms": {"Data Structures": 0.3, "Problem Solving": 0.2},
    "DBMS": {"SQL": 0.3},
    "Operating Systems": {"Linux": 0.2},
    "Computer Networks": {"Linux": 0.1},
    "Testing": {"Debugging": 0.25},
    "Selenium": {"Testing": 0.45, "Python": 0.15},
    "Terraform": {"Docker": 0.2, "AWS": 0.2, "Linux": 0.15},
    "Debugging": {"Problem Solving": 0.2},
}

CATEGORY = {
    "language": ["Java", "Python", "JavaScript", "TypeScript", "C++", "C", "C#", "Go", "Ruby", "PHP", "Kotlin", "Rust"],
    "backend": ["Spring Boot", "Spring", "Hibernate", "JPA", "REST APIs", "GraphQL", "Node.js", "Express", "Microservices"],
    "frontend": ["HTML", "CSS", "Tailwind CSS", "Bootstrap", "React", "Next.js", "Vue", "Angular", "Redux", "UI/UX", "Figma"],
    "database": ["SQL", "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "DBMS"],
    "tools": ["Git", "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux", "CI/CD", "JUnit", "Maven", "Gradle", "Postman", "Agile", "Testing", "Selenium", "Terraform", "Debugging"],
    "cs": ["Data Structures", "Algorithms", "OOP", "Operating Systems", "Computer Networks", "System Design", "Competitive Programming"],
    "data": ["Machine Learning", "Deep Learning", "Data Analysis", "Pandas", "NumPy", "Excel", "Power BI", "Tableau", "Data Visualization", "Statistics", "Data Engineering", "Spark", "Kafka"],
    "soft": ["Communication", "Problem Solving", "Teamwork", "Open Source"],
}


def _category(skill: str) -> str:
    for name, skills in CATEGORY.items():
        if skill in skills:
            return name
    return "other"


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


def mentions(skill: str, line: str) -> bool:
    aliases = {skill, *SKILLS.get(skill, [])}
    if any(
        re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", line, re.I)
        for alias in aliases
    ):
        return True
    # A joined word keeps the acronym visible ("postgresSQL", "HTML5"). Only
    # count upper-case occurrences so ordinary words such as "draws" never
    # become AWS, and never count "NoSQL" as SQL.
    if skill.isupper() and skill.isalpha() and len(skill) >= 3:
        for match in re.finditer(re.escape(skill), line):
            if line[max(0, match.start() - 2):match.start()].casefold() != "no":
                return True
    words = re.findall(r"[A-Za-z]{5,}", line)
    return any(
        _near_word(word, alias)
        for alias in aliases
        for word in words
        if len(alias) >= 6 and alias.isalpha()
    )


def canonical(name: str) -> str:
    name = name.strip()
    return next(
        (key for key, aliases in SKILLS.items() if name.casefold() in [key.casefold(), *aliases]),
        name,
    )


def distinct(names: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for name in names:
        if name.strip():
            value = canonical(name)
            seen.setdefault(value.casefold(), value)
    return list(seen.values())


def skills_in(text: str) -> list[str]:
    """Return canonical skills mentioned in *text*, ordered by first mention."""
    found: list[tuple[int, str]] = []
    for skill in SKILLS:
        positions = [
            match.start()
            for alias in SKILLS[skill]
            if (match := re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", text, re.I))
        ]
        if positions:
            found.append((min(positions), skill))
    return [skill for _, skill in sorted(found)]


def related_credit(skill: str, points: dict[str, float]) -> tuple[float, str | None]:
    """Best partial credit available from a related, evidenced skill."""
    best, source = 0.0, None
    for other, weight in RELATED.get(skill, {}).items():
        credit = weight * points.get(other, 0.0)
        if credit > best:
            best, source = credit, other
    return round(min(best, 0.9), 2), source


def category(skill: str) -> str:
    return _category(skill)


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
