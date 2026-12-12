# Technical interview guide

## Thirty-second introduction

PlacementPilot helps a student compare a résumé with a job notice and see the evidence behind each result. The student reviews the requirements, inspects the projects that support them and turns gaps into a study plan. The core workflow runs locally without a paid model.

## Two-minute explanation

A student starts with a PDF, DOCX or pasted text. FastAPI extracts readable text, identifies sections and returns them for correction. The student selects a role template or reviews a parsed notice. Saving the analysis freezes both inputs. The student can compare targets independently of later profile changes.

A versioned catalogue maps technology names and aliases to stable skills. The evidence engine checks project and experience excerpts, separates mentions from concrete activities and keeps unfamiliar requirements visible. Readiness exposes each applicable component and its normalized weight.

The React client lets the student inspect a project, simulate an improvement, create a roadmap, practice questions and prepare for an interview. The optional language model selects among locally generated wording alternatives. Invalid replies trigger offline processing. Tests cover the API, a compiled browser workflow and eleven synthetic matching profiles. Real-world parsing accuracy requires a wider independent corpus.

## Architecture discussion and five-minute demo

Use the data flow in ARCHITECTURE.md and the timed walkthrough in DEMO_GUIDE.md. Demonstrate removing a preferred group, checking an unfamiliar requirement and switching from keyword coverage to project evidence.

## Questions and answers

1. **Why develop the app?** A résumé can list tools without showing how the student used them. Evidence links let a reader inspect the source.
2. **Who reviews extracted data?** The student can correct sections and target fields before comparison.
3. **Which uploads work?** The master résumé accepts readable PDF, DOCX and UTF-8 TXT files. Students can also paste text.
4. **What happens with an image-only scan?** On supported Windows hosts, embedded images on textless pages go through local OCR. If recognition fails, the student can paste the text.
5. **Where are skills defined?** backend/data/skills.json holds stable IDs, names, aliases, categories and weighted relationships.
6. **Why version the taxonomy?** A change can alter a computed review. Cache validation includes the version.
7. **Why match longer aliases first?** A specific term such as React Native takes precedence over a shorter alias.
8. **How are unfamiliar terms handled?** Explicit unknown items keep their display text and receive a stable provisional identity.
9. **Can unknown skills alter the catalogue?** Runtime matching leaves shared catalogue data untouched.
10. **What counts as demonstrated evidence?** A named skill in an eligible section and a concrete activity can earn full exact evidence credit.
11. **What happens with a technology stack?** The project groups its lines together. A stack mention can receive partial evidence credit.
12. **Do profile URLs count?** The skill matcher removes contact links before checking names.
13. **How are metrics detected?** Shared patterns look for quantities and contextual outcomes such as document counts, reduced latency and savings.
14. **How is related credit calculated?** The matcher uses the strongest weighted neighbour with evidence.
15. **Does Python meet a machine learning requirement?** It can offer limited related credit. The requirement still lacks exact coverage.
16. **How does an OR requirement work?** An explicit alternative group occupies one slot and accepts evidence for a listed alternative.
17. **What does keyword fit measure?** Coverage across applicable target groups, with required skills weighted three times as heavily as preferred skills.
18. **How is an absent preferred group handled?** The scoring formula redistributes weight across applicable components.
19. **What happens without a target?** Readiness has an insufficient-information state. Format checks can still run.
20. **What does the simulator change?** The backend recalculates readiness from hypothetical skill or project credit in memory. The saved evidence remains available for comparison.
21. **How is an edit approved?** The analysis stores a revisioned decision. Export applies approved edits to the tailored résumé.
22. **How is model output constrained?** The model selects indices for local wording alternatives. Invalid output triggers deterministic processing.
23. **What happens if a provider times out?** The wording path uses local rules. A failed live-jobs refresh reports unavailability.
24. **What limits remote data exposure?** Wording requests contain selected bullets and suppress recognized contact patterns. An operator can leave the provider disabled.
25. **How does the app authorize reads?** A cookie-backed session resolves the student and database reads check ownership.
26. **How are conflicting edits handled?** Changes to an analysis include a revision so the server can reject a stale write.
27. **Which database does local development use?** SQLite in the workspace. SQL migrations and a PostgreSQL configuration are also present.
28. **Who controls timed test deadlines?** The server records attempt timing and calculates results on submission.
29. **How is matching evaluated?** The harness compares predicted target presence with hand-labelled examples and reports precision, recall and F1.
30. **What evidence would support a wider rollout?** Independent labelled résumés with difficult layouts, multiuser load tests, PostgreSQL verification and an environment-specific deployment review.
