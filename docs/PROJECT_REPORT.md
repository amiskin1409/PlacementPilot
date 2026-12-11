# PlacementPilot project report

## Abstract

PlacementPilot connects résumé evidence, job requirements and placement preparation in a single local application. A student can inspect why a skill received credit and then move from a missing requirement to practice, a project or an interview drill. The implemented system uses deterministic scoring and an optional constrained editing assistant.

## Problem and objectives

Keyword coverage alone offers limited guidance on what a candidate has actually demonstrated. A profile link can contain a technology name. A technology stack can list a tool without explaining its use. The project aims to preserve source evidence, expose ambiguous matches, retain unfamiliar job requirements and give students actionable preparation steps. It also needs to preserve existing student work when an analysis changes.

## Existing and proposed system

The existing application already provided authenticated profiles, role comparison, practice, job matching and tracking. The upgrade adds a data-driven taxonomy, project grouping, alternative requirements and normalized readiness. Students can trace evidence and explore a hypothetical skill improvement using the existing Analysis page.

## Design and implementation

The React client talks to FastAPI, which stores a reviewed profile and per-target snapshots. A versioned catalogue normalizes aliases. A deterministic parser assigns sections and groups projects. Skill rows combine exact evidence, related credit and cited source text. Readiness uses only applicable components. Timed attempts, roadmaps, export and account data use the same owner model. Source selection and review precede PDF generation.

Optional AI chooses among bounded local edits. It cannot insert generated claims into the résumé. The offline workflow covers the entire analysis path. The architecture, API, relational model, scoring formula and privacy behavior are detailed in the companion documents.

## Testing and results

The original three acceptance suites passed at baseline. An additional targeted regression suite exercises AI requirements, unknowns, project stacks, dates, links, alternatives, optional groups, related credit and constrained provider replies. Browser automation checks the compiled application. On eleven labelled synthetic snippets, target-presence F1 rose from 0.842 to 1.000. The small development corpus limits generalization. See EVALUATION_REPORT.md and PERFORMANCE_REPORT.md for denominators and timing.

## Limitations and future work

The application needs independent evaluation on unseen résumés, multicolumn PDFs and realistic mixed job requirements. Role ranking and readiness are document heuristics. Their relationship to hiring outcomes is unmeasured. Public deployment and live providers require separate verification. Optional voice coaching, model-assisted document extraction and a wider multilingual evaluation remain future work.

## Conclusion and project references

The implemented workflow preserves a visible connection between each target, the candidate’s source material and a next preparation step. Project references are the checked-in implementation in backend/catalog.py, backend/evidence.py and backend/match.py, its labelled evaluation in backend/evaluate.py, and the test reports in this directory.
