"""Extract reviewable requirements from a job notice without changing the saved target schema."""
import re

from .eligibility import EXPERIENCE_PERMISSION
from .catalog import canonical, distinct, skills_in


REQUIRED = r"required|mandatory|essential|must[- ]have"
PREFERRED = r"preferred|desirable|optional|nice[- ]to[- ]have|good[- ]to[- ]have|(?:an? )?added advantage|a (?:plus|bonus)"
FIELD = re.compile(
    rf"^(?:(?P<preferred>{PREFERRED})(?: technical| core)?(?: skills| qualifications| requirements)?|"
    rf"(?P<required>{REQUIRED})(?: technical| core)?(?: skills| qualifications| requirements)?|"
    r"(?P<requirements>requirements|minimum qualifications|basic qualifications)|"
    r"(?P<responsibilities>responsibilities|duties)|(?P<eligibility>eligibility|qualifications?|education)|"
    r"(?P<deadlines>deadline|closing date|apply by))\b\s*[:–—-]?\s*", re.I)
ENDING = re.compile(rf"\s+(?:(?:is|are|would be)\s+)?(?P<marker>{PREFERRED}|{REQUIRED})[.!]?\s*$", re.I)
WAIVED = re.compile(r"\b(?:not (?:required|necessary|mandatory)|no need for|(?:do|does) not require|need not|without requiring|no (?:prior |previous )?(?:[\w+#.-]+ ){0,4}experience (?:is )?(?:required|necessary))\b", re.I)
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
    r"\n|;|(?<=[.!?])\s+(?=[A-Z])|,?\s+\b(?:but|whereas|however)\s+(?!(?:only|except|unless|provided|if)\b)|"
    rf"(?:,|\s+and)\s*(?=(?:{REQUIRED}|{PREFERRED})\b)", re.I)
METADATA = re.compile(r"^(?:role|title|company|about us|work mode)\s*:", re.I)


def notice_clauses(raw):
    raw = re.sub(r"(?:,\s*|\s+and\s+)(?=(?:minimum (?:cgpa|\d)|cgpa|no active backlogs|"
                 r"work authori[sz]ation|willingness to learn|graduation year|location:))", "\n", raw, flags=re.I)
    for clause in CLAUSES.split(raw):
        pieces = re.split(r"(,\s*|\s+and\s+)", clause, flags=re.I)
        pending = [pieces[0]]
        for index in range(1, len(pieces), 2):
            delimiter, following = pieces[index:index + 2]
            qualifier = re.match(r"(?:but\s+)?(?:only|except|unless|provided|if)\b", following, re.I)
            separate_waiver = (FIELD.match(pending[0].strip()) and WAIVED.search(following)
                               and not re.search(r"\bare not\b", following, re.I))
            if not qualifier and (ENDING.search(pending[-1]) or separate_waiver):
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


def normalize_target(fields):
    """Canonicalize reviewed slots once, preserving the displayed option order."""
    result = dict(fields)
    claimed = set()
    required_options = set()
    for group in ("required", "preferred"):
        slots = []
        for term in fields.get(group, []):
            options = distinct(re.split(r"\s+or\s+", term.strip(), flags=re.I))
            key = frozenset(option.casefold() for option in options)
            if not key or key in claimed or (group == "preferred" and key <= required_options):
                continue
            slots.append(" or ".join(options))
            claimed.add(key)
            if group == "required":
                required_options.update(key)
        result[group] = slots
    return result


def listed_terms(text, explicit, review):
    if re.search(r"\band/or\b", text, re.I) or (re.search(r"[()]", text) and re.search(r"\bor\b", text, re.I)):
        review.append(text.strip())
        return []
    comma_parts = [part.strip() for part in text.split(",") if part.strip()]
    is_long_skill_list = len(comma_parts) >= 5 and not re.search(r",\s+or\b", text, re.I)
    if not is_long_skill_list and re.search(r"\bor\b[^,]+,", text, re.I):
        review.append(text.strip())
        return []
    either = re.fullmatch(r"(.+?)\s+with\s+(?:either\s+)?(.+?\s+or\s+.+)", text, re.I)
    if either:
        return listed_terms(either[1], explicit, review) + listed_terms(either[2], explicit, review)
    text = re.sub(r"^either\s+", "", text, flags=re.I)
    if not is_long_skill_list and re.search(r"\band\b.*\bor\b", text, re.I):
        review.append(text.strip())
        return []
    result = []
    outer_segments = re.split(r"[•]|,", text) if is_long_skill_list else [text]
    for segment in outer_segments:
        if is_long_skill_list and re.search(r"\band\b.*\bor\b", segment, re.I):
            review.append(segment.strip())
            continue
        for clause in re.split(r"[•]|\s+and\s+", segment, flags=re.I):
            terms = []
            inner_pattern = r"\s+or\s+" if is_long_skill_list else r",|\s+or\s+"
            for item in re.split(inner_pattern, clause, flags=re.I):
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
                    if (any(char.isalpha() for char in term) and len(words) <= 4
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
        clause = re.sub(r"^\s*(?:[-*•·▪]+\s*|\d+[.)]\s+)", "", raw_clause).strip()
        if len(clause) > 2000:
            out.setdefault("review", []).append(clause)
            continue
        if not clause or METADATA.match(clause):
            continue
        waiver_heading = re.match(r"(?:not required|not mandatory|no need for)\s*:", clause, re.I)
        if waiver_heading:
            if not clause[waiver_heading.end():].strip():
                section = "waived"
            out.setdefault("review", []).append(clause)
            continue
        if re.search(r"\b(?:willingness to learn|willing to learn|opportunity to learn)\b", clause, re.I):
            out.setdefault("review", []).append(clause)
            continue
        if EXPERIENCE_PERMISSION.search(clause) or re.search(r"\b(?:cgpa|gpa|backlogs?|graduat(?:ion|ing) (?:year|class)|(?:class|batch) of 20\d{2}|20\d{2} graduates?|work authori[sz]ation|"
                     r"fresher[s]?|no (?:prior |previous )?experience (?:is )?(?:necessary|required)|location\s*:|"
                     r"(?:based|reside|located) in|\d+(?:\.\d+)?\s*%\s*(?:academic|marks|aggregate))", clause, re.I):
            out["eligibility"].append(clause)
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
        elif section == "waived" and not ENDING.search(text):
            out.setdefault("review", []).append("Not required: " + clause)
            continue
        if not heading and re.match(r"(?:familiarity with|exposure to)\b", text, re.I) and section in (None, "preferred"):
            group, explicit = "preferred", True
        if not explicit and (DIRECTIVE.search(text) or FILLER.search(text)):
            explicit = True
        if not text:
            continue
        if group in ("eligibility", "responsibilities", "deadlines") and (heading or not ENDING.search(text)):
            out[group].append(clause)
            continue
        if WAIVED.search(text):
            out.setdefault("review", []).append(clause)
            continue
        ending = ENDING.search(text)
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
        if not explicit and re.match(r"(?:our|we|you will|you would|the team)\b", text, re.I) and not ending:
            if skills_in(text):
                out.setdefault("review", []).append(clause)
            continue
        review = []
        out[group].extend(listed_terms(text, explicit, review))
        if review:
            out.setdefault("review", []).extend(review)
    for field in out:
        out[field] = list(dict.fromkeys(out[field]))
    return normalize_target(out)
