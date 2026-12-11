# Implementation tracker

## Current checkout

Branch main. Baseline 0112434. The application keeps its PlacementPilot identity and its existing frontend, backend and database schema. The working changes are local. No push or deployment was performed.

## Verification and scope

| Brief area | Verified implementation | Outstanding work |
|---|---|---|
| Audit and eight reported defects, sections 3-4 | Baseline suites, code inspection and targeted fixtures. See AUDIT_REPORT.md for the original ten findings and the second-pass V2 findings. | Broader discovery on real documents |
| Taxonomy, normalization and parsing, sections 5-7 | 365 versioned skills (version 2) with categories, aliases, stable and provisional IDs, optional metadata, bounded matching, context-sensitive `Go`/`MCP`, spelling tolerance, explicit stack grouping, aligned two-column PDF reading order, ordered DOCX tables, contact filtering, contextual metrics, optional local OCR | Irregular multicolumn layouts, richer prerequisites for every entry, confidence calibration |
| Hybrid and agentic processing, sections 8-9 | Offline analysis and optional validated wording choices; provider output can only select among local edits | Model-assisted extraction and optional orchestrated workflow |
| Evidence, notices and scoring, sections 10-12 | Evidence levels 0-4 with provenance, source excerpts, stack evidence, unknown list items, explicit alternatives, renormalised readiness with an insufficient-information state | Mixed free-form clauses, richer experience thresholds and extraction uncertainty |
| Roles, gaps, planning and tailoring, sections 13-16 | 37 role packs, ranked coverage, skill rows, gap-based project suggestions, roadmap and approved PDF export | Adjacent and long-term role recommendations, richer scheduling constraints |
| Evidence graph, simulator, projects and coaching, sections 17-20 | Expandable project-to-skill evidence, hypothetical keyword coverage, role projects, written-answer structure feedback | Multi-hop graph exploration, simulation across full readiness, semantic answer evaluation, voice |
| Practice, jobs, applications and dashboard, sections 21-24 | Existing API acceptance verifies timed practice, curated jobs, tracker and dashboard | External job feeds and partner-session integrations need live credentials or agreements |
| Frontend, API, storage, security and performance, sections 25-30 | Real browser smoke test on this revision, account deletion and isolation, typed payloads, SQLite foreign keys, request IDs, bounded auth attempts, per-analysis tokenization cache | Mobile accessibility audit, PostgreSQL workload verification, shared rate limiting and production operations |
| Private regression and evaluation, sections 31-33 | Synthetic AI résumé, nine-skill JD, eighteen labelled candidate snippets, structure and requirement tasks and a local PDF test entry point | Original PDF absent. Independent extraction labels and a larger held-out dataset needed |
| Developer experience and delivery, sections 34-42 | Local launch path, build, test harness, CI definition, Dockerfile and compose app service, audit, methodology, reports | Hosted CI, public deployment review and live-provider verification |

## Resume work

Most recent completed work added evidence levels 0-4 with provenance, context-sensitive `Go`/`MCP` tokens, project subtitle and bare-stack grouping, requirement-framing cleanup, category label unification, optional taxonomy metadata, an expanded evaluation set, a Dockerfile and a compose app service. Source changes span the catalogue, evidence, matching, requirements parser, evaluation harness and React Analysis page, plus taxonomy data and documentation.

The next core task is evaluation on independently labelled, unseen documents, especially irregular columns and ambiguous free-form notices. If the private résumé becomes available, place it in `local_tests/resume.pdf` and run the focused suite, then review detected project boundaries against the original privately.

Run the following from the checkout with its virtual environment active.

1. python -m unittest backend.test_career_analysis
2. python -m backend.acceptance
3. python -m backend.acceptance_v2
4. python -m backend.acceptance_v3
5. python -m backend.evaluate
6. npm.cmd run build
7. python -m backend.browser_smoke
