"""Conservative comparisons between a reviewed condition and explicit résumé facts."""
import re

MEETS = "Meets requirement"
FAILS = "Does not meet requirement"
VERIFY = "Requires verification"
UNKNOWN = "Information unavailable"


EXPERIENCE_PERMISSION = re.compile(
    r"\b(?:freshers?\s+(?:(?:are|is)\s+)?(?:also\s+)?(?:eligible|welcome|allowed to apply)|"
    r"freshers?\s+(?:may|can)\s+(?:also\s+)?apply|open to freshers?|"
    r"no\s+(?:(?:minimum|prior|previous|professional|work|employment)\s+)*experience"
    r"(?:\s+(?:is\s+)?(?:required|necessary|needed)|\s+requirement)|"
    r"(?:prior |professional |work )?experience\s+(?:is\s+)?not\s+(?:required|necessary)|"
    r"no minimum (?:professional |work )?experience)\b", re.I)


def evaluate_condition(clause, sections):
    education = "\n".join(sections.get("education", []))
    experience = "\n".join(sections.get("experience", []))
    condition = clause.casefold()

    def numeric(threshold, pattern, text):
        matches = list(re.finditer(pattern, text, re.I))
        if not matches:
            return UNKNOWN, ""
        if len(matches) != 1:
            return VERIFY, "Multiple values need attribution to the requested qualification."
        fact = matches[0]
        return (MEETS if float(fact[1]) >= float(threshold) else FAILS), fact[0]

    if re.search(r"\b(?:not open to freshers?|freshers? (?:are |is )?not (?:eligible|allowed|welcome))\b", condition):
        return VERIFY, "The employer excludes freshers. Confirm qualifying professional experience."
    if EXPERIENCE_PERMISSION.search(condition):
        if re.search(r"\b(?:if|unless|only|except|with|must|but|provided|and|or)\b|\d+\s*years?", condition):
            return VERIFY, "Check the additional condition on the experience waiver."
        return MEETS, "The employer permits applications without prior professional experience."
    if re.search(r"\b(?:or|either|unless)\b", re.sub(r"\bor (?:a )?related discipline\b", "", condition)):
        return VERIFY, "Confirm which alternative or exception applies."
    grade = re.search(r"\bcgpa\s*(?:of|:|>=|≥)?\s*(\d+(?:\.\d+)?)", condition)
    if grade:
        if re.search(r"maximum|at most|less than|above|more than|greater than", condition):
            return VERIFY, "Confirm the threshold operator."
        if not re.search(r"/\s*10\b", education) or re.search(r"/\s*(?!10\b)\d+", condition):
            return (VERIFY if "cgpa" in education.casefold() else UNKNOWN), "Confirm the grading scale."
        return numeric(grade[1], r"\bcgpa\s*[:=]?\s*(\d+(?:\.\d+)?)\s*/\s*10\b", education)
    pct = re.search(r"(\d+(?:\.\d+)?)\s*%", condition)
    if pct:
        if re.search(r"maximum|at most|less than|above|more than|greater than|below|under|[<>]", condition):
            return VERIFY, "Confirm the percentage threshold operator."
        return numeric(pct[1], r"\b(?:academic percentage|aggregate percentage|overall percentage)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*%", education)
    if "degree" in condition or "bachelor" in condition:
        if re.search(r"bachelor.*computer science", condition) and re.search(
            r"^(?:completed|earned|awarded)\s+(?:(?:a|the|my)\s+)?bachelor(?:['’]s)?\b"
            r"(?: (?:of|in) (?:science|engineering|technology|arts))?(?: degree)? in computer science\b", education, re.I | re.M
        ):
            return MEETS, "Reviewed education explicitly records a completed computer science bachelor's degree."
        if "computer science" in condition and re.search(r"\bcomputer science\b", education, re.I):
            return VERIFY, "Reviewed education mentions Computer Science. Confirm the required degree and its completion."
        return (VERIFY if education else UNKNOWN), "Confirm completion, discipline and any accepted equivalent."
    if "graduat" in condition or re.search(r"(?:class|batch) of 20\d{2}", condition):
        years = re.findall(r"\b20\d{2}\b", condition)
        completed = re.findall(r"\bgraduated(?: in)?\s+(20\d{2})\b", education, re.I)
        if len(years) == len(completed) == 1 and "before" not in condition and "after" not in condition:
            return (MEETS if years == completed else FAILS), "Explicit graduation year " + completed[0]
        return (VERIFY if re.search(r"\b(?:graduat|expected)", education, re.I) else UNKNOWN), "Confirm the graduation year."
    if "backlog" in condition:
        explicit = re.search(r"\b(?:no|zero|0) active backlogs?\b", education, re.I)
        if explicit and "no active" in condition:
            return MEETS, explicit[0]
        count = re.search(r"\b([1-9]\d*) active backlogs?\b", education, re.I)
        if count and "no active" in condition:
            return FAILS, count[0]
        return UNKNOWN, "Active backlog information is unavailable."
    if "location" in condition or re.search(r"\b(?:based|reside|located) in\b", condition):
        header = "\n".join(sections.get("header", []))
        location = re.search(r"^(?:current location|residence)\s*:\s*(.+)$", header, re.I | re.M)
        if location:
            return VERIFY, "Confirm the location or relocation restriction against the declared residence."
        return UNKNOWN, "No declared residence or relocation eligibility."
    if re.search(r"\b(?:service\s+bond|service\s+agreement|employment\s+bond|\bbond\b.*(?:year|month|lakh|inr|rs))\b", condition):
        return VERIFY, "The employer mentions a service bond or agreement. Review the duration and terms before applying."
    if re.search(r"\b(?:freshers?|experience|years?)\b", condition):
        zero = re.search(r"\bno (?:prior )?professional (?:employment )?experience\b", experience, re.I)
        entry = re.fullmatch(r"(?:experience:\s*)?(?:freshers?\s*[/,]\s*)?0\s*[-–]\s*(\d+)\s*years?[.!]?", condition.strip())
        if entry:
            if zero:
                return MEETS, "The range includes freshers. Reviewed experience states: " + zero[0]
            return (VERIFY if experience else UNKNOWN), f"The range includes freshers. Confirm professional experience is within 0–{entry[1]} years."
        if zero and re.fullmatch(r"(?:experience:\s*)?freshers?[.!]?", condition.strip()):
            return MEETS, zero[0]
        years = re.search(r"(?:minimum(?: of)?|at least)\s*(\d+(?:\.\d+)?)\s*years?", condition)
        if years and zero:
            return (FAILS if float(years[1]) > 0 else MEETS), zero[0]
        if years:
            return numeric(years[1], r"\b(\d+(?:\.\d+)?)\s*years? of professional experience\b", experience)
        return (VERIFY if experience else UNKNOWN), "Confirm relevant professional experience."
    return UNKNOWN, "Confirm this condition directly with the employer or candidate."


def assess(clauses, sections):
    results = []
    for line in clauses:
        conditions = re.split(r";|\s+and\s+(?=(?:(?:a |an )?(?:degree|bachelor)|(?:a )?cgpa|freshers?|no (?:minimum|prior|professional|work|experience)|no active|work authori|minimum |\d+\s*%|graduation year|location))", line, flags=re.I)
        for clause in conditions:
            if clause.strip():
                status, reason = evaluate_condition(clause, sections)
                results.append({"condition": clause.strip(), "status": status, "reason": reason})
    return results
