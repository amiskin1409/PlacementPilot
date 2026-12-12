# Phase 1 QA Report — Résumé Parsing

Date: 2026-12-12  
Scope: PDF/DOCX/TXT résumé extraction, sectioning, normalization, structured details,
ATS/role/evidence consistency, and regression coverage.  
Environment: Windows, local SQLite, Python venv, no live AI provider, no PostgreSQL,
no hosted CI. The private candidate résumé is not present in the repository; all
fixtures below are synthetic and anonymized.

## Result

All reproducible Phase 1 defects were fixed and covered by regression tests.
The mandatory suites are green:

| Check | Result |
| --- | --- |
| `python -m backend.acceptance` | PASS |
| `python -m backend.acceptance_v2` | PASS |
| `python -m backend.acceptance_v3` | PASS |
| `python -m pytest backend -q` | 40 passed, 1 skipped, 12 subtests passed |
| New parsing regressions (`backend/test_resume_parsing.py`) | 8 passed |
| `npm run build` | PASS |
| `python -m pip check` | No broken requirements |

The single skip is the existing private-résumé test (`Private résumé PDF unavailable`).

## Critical runtime defect found during audit

**Symptom:** `POST /api/upload` raised
`AttributeError: module 'backend.evidence' has no attribute 'profile_details'`.

**Root cause:** an in-progress parser change wired `main.upload()` to
`ev.profile_details(...)` but the function did not exist. The same in-progress
change also narrowed the `PUT /api/profile` allowed-key check and accidentally
removed `summary`, so saving a reviewed résumé returned HTTP 422.

**Fix:** implemented `evidence.profile_details()` and restored `summary` to the
allowed section keys. `upload` now returns a complete contract and `PUT
/api/profile` rebuilds details from the reviewed sections server-side.

Files: `backend/main.py:227-264`, `backend/evidence.py:695-739`.

## Defect-by-defect findings

### BUG 1 — Degree and CGPA after certifications

**Root cause:** “certifications” was only an alias of `achievements`. There was no
semantic grouping pass, so a degree/CGPA line exported after the credentials
heading stayed in the credentials block and was never associated with an
institution.

**Fix:** added a generic institution/degree/score classifier and a redistribution
pass. Academic lines found in `certifications`, `achievements` or `other` move to
`education`; `education_entries()` groups institution, degree, dates, location,
score and coursework without hardcoding institution names.
`profile_details()` exposes the grouped result.

Files: `backend/evidence.py:400-580`, `backend/evidence.py:695-739`.

Before (reproduced against `HEAD~1` with the synthetic fixture):

```
education: ["Synthetic Institute of Technology", "Bengaluru, Karnataka",
            "Data Structures, OOP, Operating Systems, DBMS"]
achievements: ["AWS Certified Cloud Practitioner - Amazon Web Services, 2024",
               "Bachelor of Engineering in Computer Science", "CGPA: 8.35/10"]
certifications: absent
```

After:

```
education: [{
  institution: "Synthetic Institute of Technology",
  degree: "Bachelor of Engineering in Computer Science",
  score: "CGPA: 8.35/10",
  location: "Bengaluru, Karnataka",
  coursework: ["Data Structures", "OOP", "Operating Systems", "DBMS"]
}]
certifications: ["AWS Certified Cloud Practitioner - Amazon Web Services, 2024"]
```

Test: `test_degree_and_cgpa_group_under_institution_after_certifications`.

### BUG 2 — Relevant coursework treated as experience/project material

**Root cause:** no first-class academic-knowledge classification. Coursework text
could be read as ordinary section content and did not appear as a distinct
academic list.

**Fix:** `Relevant Coursework` is recognized as an education heading, and the
coursework parser extracts comma/semicolon lists, including common CS subjects
(DSA, OOP, OS, DBMS). Coursework is stored under the education entry and in
`details.coursework`, separate from projects and employment.

Files: `backend/evidence.py:18-28`, `backend/evidence.py:497-552`.

Test: `test_relevant_coursework_stays_academic_not_a_project`.

### BUG 3 — Skill spelling normalization

**Root cause:** aliases were too narrow. `canonical("scikit-lean")`,
`canonical("SQLlite")` and `canonical("postgresSQL")` returned the raw text, so
ATS, role fit, evidence and gaps could miss listed skills.

**Fix:** added aliases for `scikit-lean`, `scikitlearn`, `scikit learn`, `SQLlite`,
`postgresSQL`, `fast api`/`fast-api`, and a composite rule for `C/C++`.
`normalise_skill_names()` expands `C/C++` to `C` and `C++` for structured output
while scans still return both languages. The original upload remains in
`profile.raw`; repaired reading text is `profile.normalized_raw`; canonical
skills are exposed in `details.normalized_skills`. ATS, role fit, evidence and
gap analysis all use the shared catalogue scanner, so they now agree.

Files: `backend/data/skills.json:134-142,158-166,1171-1180,3415-3428`,
`backend/catalog.py:173-270`.

Before → after:

| Input | Before | After |
| --- | --- | --- |
| `fastAPI` | `FastAPI` | `FastAPI` |
| `scikit-lean` | `scikit-lean` | `Scikit-learn` |
| `SQLlite` | `SQLlite` | `SQLite` |
| `postgresSQL` | `postgresSQL` | `PostgreSQL` |
| `flask` | `Flask` | `Flask` |
| `C/C++` | `C/C++` | `C and C++` (plus `C`, `C++` in scans) |

Test: `test_required_normalization_spellings_are_canonical`.

### BUG 4 — Missing spaces in PDF text

**Root cause:** the primary pypdf extraction emitted one word per line or joined
runs when a PDF positioned words without space glyphs. The previous secondary
pass only joined whole text lines; it could not recover gaps inside a line
(`andhistorical` stayed joined).

**Fix:** the secondary extractor now rebuilds rows from glyph coordinates and
baselines, inserting a space only when the visual gap is large enough and both
neighbouring glyphs are alphanumeric. This preserves `PostgreSQL`, `FastAPI`,
`JavaScript`, `scikit-learn`, hyphens and punctuation. A conservative dictionary
pass repairs remaining long runs, and a punctuation pass restores spaces after
commas/semicolons. `raw` keeps the untouched extractor output;
`normalized_raw` contains the repaired reading text used for sections.

Files: `backend/documents.py:36-182`, `backend/main.py:227-236`.

Before → after for the reproduced run:

```
Implementedportfolioanalyticsincludingprofit/losscalculation,assetallocation,andhistoricalperformancetracking.
```

→

```
Implemented portfolio analytics including profit/loss calculation, asset allocation, and historical performance tracking.
```

Test: `test_jammed_pdf_words_are_repaired_without_splitting_technologies`.

### BUG 5 — Certifications mixed with education/achievements

**Root cause:** certifications and awards shared the `achievements` section, and
there was no credential parser.

**Fix:** added a dedicated `certifications` section and `certification_entries()`,
which extracts title, issuer and date from delimited lines and common issuer
names. Academic lines are removed from credentials. Achievements remain a
separate section. Review/PDF export and ATS heading counts were updated for the
new section.

Files: `backend/evidence.py:37-52,582-614`, `backend/match.py:192-193`,
`backend/review.py:80,199-202`, `backend/routes/review.py:26-29`.

Test: `test_certifications_have_title_issuer_and_date_and_stay_separate`.

### BUG 6 — Skill categorization and evidence level

**Root cause:** no grouped structured skill view; project stack skills and
demonstrated skills were not exposed separately.

**Fix:** `skill_inventory()` classifies canonical skills into programming
languages, frontend, backend, databases, ML, developer tools, and `other`.
`details.skill_evidence` keeps `listed`, `project` (explicit stack lines) and
`demonstrated` (concrete activity bullets) separate. Unknown labels are retained
as `other` rather than being given invented experience.

Files: `backend/catalog.py:245-270`, `backend/evidence.py:616-643`.

Test: `test_skills_are_grouped_and_keep_their_evidence_source`.

### BUG 7 — Fabricated summary and empty experience state

**Root cause:** pre-heading name/contact lines were treated as a professional
summary, and there was no explicit empty state for missing experience.

**Fix:** `details.summary.present` is true only for substantive summary lines;
names, email addresses, phone numbers and links are reported separately as
`header`. When no experience exists, `details.experience` returns a meaningful
message and keeps academic projects in `details.projects` — they are never
converted into employment. `POST /api/profile/summary-suggestion` is optional:
without a provider it returns HTTP 503 and saves nothing; with a provider it
returns text labelled “AI suggestion — review and approve before saving” and
rejects any skill not present in the source.

Files: `backend/evidence.py:645-693`, `backend/main.py:253-264`.

Tests: `test_no_fabricated_summary_and_no_employment_from_academic_projects`,
`test_ai_summary_is_only_a_suggestion_and_cannot_invent_skills`.

## Preservation checks

The following existing behaviors remain green in the mandatory suites:

- three separately identified projects and their stacks;
- all project bullets, including hyphenated continuation;
- two certifications in a dedicated section;
- skill deduplication;
- reviewed-profile preservation (`/api/profile` still stores the reviewed text);
- evidence-based role ranking and ATS groups;
- per-student data isolation and auth;
- selectable-text PDF export;
- offline AI fallback.

## Files changed

| File | Change |
| --- | --- |
| `backend/evidence.py` | Certifications section, academic redistribution, education/certification/skill/summary details, profile details |
| `backend/documents.py` | Glyph-coordinate row reconstruction, conservative word-gap repair |
| `backend/catalog.py` | Composite `C/C++`, six skill groups, canonical skill-list helper |
| `backend/data/skills.json` | Required normalization aliases |
| `backend/data/common_words.txt` | Local repair dictionary (new) |
| `backend/main.py` | Upload contract, original vs normalized text, structured details, summary suggestion, profile save fix |
| `backend/match.py` | Certifications heading count |
| `backend/review.py` | Certifications in review draft |
| `backend/routes/review.py` | Certifications in PDF content order |
| `backend/test_resume_parsing.py` | Eight anonymized regressions (new) |
| `requirements.txt`, `requirements.lock.txt` | `pdfminer.six` and its locked dependencies |
| `src/api.ts` | `ProfileDetails`, `normalized_raw`, `details` types |
| `src/pages/Prepare.tsx` | Structured reading panel, details/normalized text state, save contract |

## Remaining limitations

1. The real candidate PDF is absent from the repository, so verification uses an
   anonymized fixture that reproduces the reported symptoms. The private document
   must be tested locally before claiming document-specific coverage.
2. When a document contains several institutions and a stray degree line appears
   after them, grouping uses the nearest institution in section order. A
   genuinely ambiguous multi-institution document may still need a manual move.
3. Word-gap repair is intentionally conservative. Unusual proper nouns or
   acronyms that are not in the local word/technology list can remain joined;
   known technologies are protected from splitting.
4. The optional AI summary requires a configured provider. This environment has
   no provider, so only the 503/empty-state path and the “no invented skills”
   validation are exercised.
5. OCR, PostgreSQL and hosted CI were not available in this environment and were
   not re-verified.
6. `common_words.txt` is a small local heuristic dictionary, not a general
   English lexicon; it is used only for long jammed runs after coordinate
   extraction.

## Privacy and repository hygiene

- No real résumé, candidate name, email, phone, employer or database file was
  added.
- All new fixtures use synthetic names and institutions.
- `local_tests/`, `*.db`, build output and private documents remain untracked.
- The change is committed without pushing.
