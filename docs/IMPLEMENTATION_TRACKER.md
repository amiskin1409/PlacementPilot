# Implementation tracker

## Current checkout

Branch main. Baseline 0112434. The application keeps its PlacementPilot identity and its existing frontend, backend and storage. Migration 005 adds interview focus topics. The working changes are local. No push or deployment was performed.

## Verification and scope

| Brief area | Verified implementation | Outstanding work |
|---|---|---|
| Audit and eight reported defects, sections 3-4 | Baseline suites, code inspection and targeted fixtures. See AUDIT_REPORT.md for the original ten findings and the second-pass V2 findings. | Broader discovery on real documents |
| Taxonomy, normalization and parsing, sections 5-7 | 365 versioned skills (version 2) with categories, aliases, stable and provisional IDs, optional metadata, bounded matching, context-sensitive `Go`/`MCP`, spelling tolerance, explicit stack grouping, aligned and staggered two-column PDF reading order, ordered DOCX tables, contact filtering, contextual metrics, verified local Windows OCR on image-only pages | Irregular multicolumn layouts, richer prerequisites for every entry, confidence calibration |
| Hybrid and agentic processing, sections 8-9 | Offline analysis, constrained wording selection and opt-in review of uncertain job clauses with source-checked suggestions | Live model quality evaluation and optional agent orchestration |
| Evidence, notices and scoring, sections 10-12 | Evidence levels 0-4 with provenance, source excerpts, stack evidence, unknown list items, explicit alternatives, renormalised readiness with an insufficient-information state | Ambiguous notices still need human review. Explicit experience thresholds are preserved as eligibility text. |
| Roles, gaps, planning and tailoring, sections 13-16 | 37 role packs, ranked coverage, skill rows, evidence-backed adjacent and stretch paths, gap-based project milestones, roadmap and approved PDF export | Independent validation of career-path suggestions and richer scheduling constraints |
| Evidence graph, simulator, projects and coaching, sections 17-20 | Expandable project-to-skill evidence, read-only scoring-engine projections with cross-role comparison, project briefs, interview rubrics and roadmap follow-up | Multi-hop graph exploration, semantic grading of open-ended answers and optional voice |
| Practice, jobs, applications and dashboard, sections 21-24 | Existing API acceptance verifies timed practice, curated jobs, tracker and dashboard | External job feeds and partner-session integrations need live credentials or agreements |
| Frontend, API, storage, security and performance, sections 25-30 | Real browser smoke test on this revision, account deletion and isolation, typed payloads, SQLite foreign keys, request IDs, bounded auth attempts, per-analysis tokenization cache | Broader accessibility audit, PostgreSQL workload verification, shared rate limiting and production operations |
| Private regression and evaluation, sections 31-33 | Synthetic AI résumé, nine-skill JD, eighteen labelled candidate snippets, structure and requirement tasks and a local PDF test entry point | Original PDF absent. Independent extraction labels and a larger held-out dataset needed |
| Developer experience and delivery, sections 34-42 | Clean Windows install, local launch path, build, test harness, CI definition, Dockerfile and compose app service, audit, methodology, reports | Hosted CI, public deployment review and live-provider verification |

## Resume work

The December 12 acceptance review covers all 22 core criteria in AUDIT_REPORT.md. Tests exercised optical recognition, uncertain requirements, hypothetical scoring, interview feedback, account isolation and rollback on a failed SQLite migration. The compiled browser smoke test includes desktop and mobile.

The next core task is evaluation on independently labelled, unseen documents, especially irregular columns and ambiguous free-form notices. If the private résumé becomes available, place it in `local_tests/resume.pdf` and run the focused suite, then review detected project boundaries against the original privately.

Run the following from the checkout with its virtual environment active.

1. python -m unittest backend.test_career_analysis
2. python -m backend.acceptance
3. python -m backend.acceptance_v2
4. python -m backend.acceptance_v3
5. python -m backend.evaluate
6. npm.cmd run build
7. python -m backend.browser_smoke
