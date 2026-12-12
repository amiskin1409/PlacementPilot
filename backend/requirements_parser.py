"""Extract reviewable requirements from a job notice without changing the saved target schema."""
import re

from .catalog import canonical, distinct, skills_in


REQUIRED = r"required|mandatory|essential|must[- ]have"
PREFERRED = r"preferred|desirable|optional|nice[- ]to[- ]have|a (?:plus|bonus)"
FIELD = re.compile(
    rf"^(?:(?P<preferred>{PREFERRED})(?: skills| qualifications| requirements)?|"
    rf"(?P<required>{REQUIRED})(?: skills| qualifications| requirements)?|"
    r"(?P<requirements>requirements|minimum qualifications|basic qualifications)|"
    r"(?P<responsibilities>responsibilities|duties)|(?P<eligibility>eligibility)|"
    r"(?P<deadlines>deadline|closing date|apply by))\b\s*[:–—-]?\s*", re.I)
ENDING = re.compile(rf"\s+(?:(?:is|are|would be)\s+)?(?P<marker>{PREFERRED}|{REQUIRED})[.!]?\s*$", re.I)
WAIVED = re.compile(r"\b(?:not (?:required|necessary|mandatory)|no (?:prior |previous )?(?:[\w+#.-]+ ){0,4}experience (?:is )?(?:required|necessary))\b", re.I)
DIRECTIVE = re.compile(
    r"^(?:(?:you should|candidates? (?:should|must)|applicants? (?:should|must)|"
    r"the (?:candidate|applicant) (?:should|must)|must)\s+(?:have|know|possess)\s+)", re.I)
FILLER = re.compile(
    r"^(?:(?:hands[- ]on\s+)?(?:experience|knowledge)\s+(?:with|in)\s+|"
    r"proficien(?:cy|t)\s+(?:with|in)\s+|familiarity\s+with\s+|exposure\s+to\s+|"
    r"understanding\s+of\s+|working\s+knowledge\s+of\s+|"
    r"strong\s+(?:skills?\s+)?(?:with|in)\s+)", re.I)
TRAILING = re.compile(
    r"\s*(?:\((?:required|preferred|mandatory|optional)\)|"
    r"\b(?:is|are)\s+(?:required|preferred|mandatory|optional|a plus|a bonus)\b.*|"
    r"\b(?:required|preferred|mandatory|optional)\s*)$", re.I)
EXPERIENCE = re.compile(
    r"\b(?:(?:at least|minimum(?: of)?|up to)\s+)?\d+(?:\s*[-–]\s*\d+|\+)?\s*(?:years?|months?)\b", re.I)
EDUCATION = re.compile(r"\b(?:bachelor['’]?s?|master['’]?s?|degree|minimum cgpa|graduation year)\b", re.I)
CLAUSES = re.compile(
    r"\n|;|(?<=[.!?])\s+(?=[A-Z])|,?\s+\b(?:but|whereas|however)\s+|"
    rf"(?:,|\s+and)\s*(?=(?:{REQUIRED}|{PREFERRED})\b)", re.I)
METADATA = re.compile(r"^(?:role|title|company|location|about us|work mode)\s*:", re.I)


def notice_clauses(raw):
    for clause in CLAUSES.split(raw):
        pieces = re.split(r"(,\s*|\s+and\s+)", clause, flags=re.I)
        pending = [pieces[0]]
        for index in range(1, len(pieces), 2):
            delimiter, following = pieces[index:index + 2]
            if ENDING.search(pending[-1]) or (FIELD.match(pending[0].strip()) and WAIVED.search(following)):
                yield "".join(pending)
                pending = [following]
            else:
                pending.extend((delimiter, following))
        yield "".join(pending)


def clean_term(item):
    """Remove requirement framing so the technology name is what remains."""
    text = item.strip(" -*•·.\t\r")
    for _ in range(2):
        text = DIRECTIVE.sub("", text).strip()
        text = FILLER.sub("", text).strip()
    text = TRAILING.sub("", text)
    return text.strip(" -*•·.,;:")


def listed_terms(text, explicit, review):
    result = []
    for clause in re.split(r"[•]|\s+and\s+", text, flags=re.I):
        terms = []
        for item in re.split(r",|\s+or\s+", clause, flags=re.I):
            if not item or WAIVED.search(item):
                continue
            term = clean_term(item)
            if not term:
                continue
            names = skills_in(term)
            if names:
                terms.extend(names)
                # Keep unfamiliar product names occurring beside a known skill in prose.
                for token in re.findall(r"\b(?:[A-Z][a-z0-9]+){2,}[A-Za-z0-9]*\b", term):
                    if not skills_in(token):
                        terms.append(token)
                if explicit and len(term.split()) > 4 and canonical(term) not in names:
                    review.append(item.strip())
            elif explicit:
                # Preserve an unfamiliar requirement instead of dropping it.
                # Reject sentence fragments so prose does not become a skill.
                words = term.split()
                if (len(words) <= 4
                        and not re.match(r"^(?:our|your|their|the|this|that|a|an|his|her|its)\b", term, re.I)
                        and not re.search(
                            r"\b(?:is|are|be|have|has|will|can|should|must|know|knows|use|uses|used)\b",
                            term, re.I)):
                    terms.append(canonical(term))
                else:
                    review.append(item.strip())
        if terms:
            result.extend([" or ".join(distinct(terms))] if re.search(r"\s+or\s+", clause, re.I) else terms)
    return result


def parse_target(raw):
    out = {key: [] for key in ("required", "preferred", "responsibilities", "eligibility", "deadlines")}
    section = None
    for raw_clause in notice_clauses(raw):
        clause = raw_clause.strip(" \t\r•")
        if not clause or METADATA.match(clause):
            continue
        if not section and re.search(r"\b(?:intern|internship|preparation|engineer|developer)\.?$", clause, re.I):
            continue
        group = section or "required"
        explicit = section is not None
        text = clause
        heading = FIELD.match(clause)
        if heading:
            section = group = "required" if heading.lastgroup == "requirements" else heading.lastgroup
            text = clause[heading.end():].strip()
            explicit = True
        if not explicit and (DIRECTIVE.search(text) or FILLER.search(text)):
            explicit = True
        if not text:
            continue
        if group in ("eligibility", "responsibilities", "deadlines") and (heading or not ENDING.search(text)):
            out[group].append(clause)
            continue
        if WAIVED.search(text) and "," not in text and not re.search(r"\s+and\s+", text, re.I):
            continue
        ending = None if WAIVED.search(text) else ENDING.search(text)
        if ending:
            group = "preferred" if re.fullmatch(PREFERRED, ending["marker"], re.I) else "required"
            text = text[:ending.start()].strip()
            explicit = True
        if EXPERIENCE.search(text) or EDUCATION.search(text):
            out["eligibility"].append(clause)
            if EDUCATION.search(text) and not EXPERIENCE.search(text):
                continue
            # Only technology names contribute to coverage. Record the threshold verbatim.
            explicit = False
        review = []
        out[group].extend(listed_terms(text, explicit, review))
        if review:
            out.setdefault("review", []).extend(review)
    out["required"] = distinct(out["required"])
    out["preferred"] = [term for term in distinct(out["preferred"]) if term not in out["required"]]
    return out
