# PlacementPilot Release Notes

# Changelog

## December 12, 2026

- Expanded the taxonomy to 365 skills (version 2) with unified category labels, optional metadata (subcategory, prerequisites, roles, description, ambiguity) and aliases for Natural Language Processing and Technical Documentation.
- Added evidence levels 0–4 with provenance (source section, project, excerpt, verification) to the skill rows and the Analysis evidence view.
- Made `Go` case-insensitive when framed as a skill, accepted lone and list-item `MCP`, and kept ambiguous prose rejected.
- Dropped all-caps project/experience subtitles such as `PROJECTS — GEN AI / AGENTIC AI`, kept bare technology stack lines attached to their project, and removed requirement framing (`experience with`, `knowledge of`) while preserving unfamiliar terms.
- Renormalised readiness across applicable components, exposed `original_weight` and the insufficient-information state, and surfaced uncatalogued requirements and alternative groups in the UI.
- Expanded the labelled evaluation to 18 profiles plus four structure and four requirement cases; added a multi-stage Dockerfile and a compose app service; added CI evaluation step.
- Added regression tests for headings, bare stacks, evidence levels, ambiguous tokens, requirement framing, normalisation, bounds and unknown requirements.

## December 11, 2026

- Added a 364-skill taxonomy, Generative AI Engineer role, provisional skill identities, project evidence and weighted readiness.
- Preserved unfamiliar explicit requirements and alternative groups. Tightened heading parsing, URL filtering and metric detection.
- Added hypothetical skill coverage, project evidence browsing and written interview structure feedback.
- Constrained provider wording to local alternatives. Added account deletion, local authentication throttling, request tracing and cache versioning.
- Added synthetic regressions, a labelled evaluation, a headless browser smoke test and CI configuration.
## December 12 acceptance pass

- Added local Windows OCR for image-only PDF pages, including mixed text/scan documents, and verified staggered two-column reading order.
- Separated mandatory, preferred and waived requirements in prose. Preserved uncertain clauses for review and added opt-in, source-validated AI suggestions.
- Connected hypothetical readiness and cross-role comparisons to the existing scoring engine. Added evidence-backed career paths and portfolio project milestones.
- Added reference concepts and follow-up questions to interview practice. New roadmaps surface topics to revisit. Migration 005 stores only the topic, role and owner.
- Verified fresh Windows installation, rollback and retry on SQLite, private scenario access and mobile navigation.
