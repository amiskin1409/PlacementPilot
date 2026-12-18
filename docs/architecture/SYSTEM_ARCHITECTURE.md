# System Architecture

## Architecture Overview

*Source: `ARCHITECTURE.md`*

PlacementPilot is a single-origin web application: a React 19 + TypeScript client, a FastAPI API, and SQLAlchemy over SQLite (default) or PostgreSQL. The browser never talks to the database directly. The compiled client and the API are served together by `backend/serve.py`, which mounts the Vite `dist` folder after the API routes.

## Runtime topology

```mermaid
flowchart LR
  Browser[Browser: React client] -->|JSON + session cookie| API[FastAPI app]
  API --> Auth[Session + ownership checks]
  API --> Match[Evidence / matching / review]
  API --> PDF[ReportLab PDF generation]
  API --> DB[(SQLite or PostgreSQL)]
  Match --> Data[backend/data: roles, skills, questions, jobs, resources]
  API -. optional .-> LLM[OpenAI-compatible endpoint]
  API -. optional .-> Jobs[Licensed job provider]
```

- **Local:** `Start Placement Pilot.cmd` builds the client, then uvicorn serves `backend.serve:app` on `127.0.0.1:8010`.
- **Container:** the multi-stage `Dockerfile` builds `dist` and runs the same ASGI app; `compose.yaml` adds PostgreSQL.
- **CI:** `.github/workflows/verify.yml` installs locked dependencies, builds, and runs pytest, the Chrome smoke test, the three acceptance programs and the evaluation harness.

## End-to-end flow

```mermaid
flowchart LR
  Upload[PDF, DOCX, TXT or pasted text] --> Parse[Extract text and sections]
  Parse --> Review[Student reviews master profile]
  Notice[Notice or role template] --> Target[Student reviews requirements]
  Review --> Snapshot[Owned analysis snapshot]
  Target --> Snapshot
  Taxonomy[Versioned taxonomy] --> Match[Skill and evidence matching]
  Snapshot --> Match
  Match --> Analysis[Coverage, readiness and source excerpts]
  Analysis --> Roadmap[Study plan and project suggestions]
  Analysis --> Export[Approved edits and PDF]
  Analysis --> Simulation[Read-only readiness simulation]
  Review --> Roles[Rank role packs]
  Export --> Tracker[Application tracker]
  Analysis --> Practice[Timed practice]
  Practice --> Interview[Interview preparation]
```

An analysis freezes the reviewed profile and the normalised target. Later edits to either side do not silently rewrite an existing analysis; a revision mismatch forces the student to reopen the analysis before exporting.

## Backend modules

| Module | Responsibility |
| --- | --- |
| `backend/main.py` | App assembly, auth, upload/parse, analyses, profile, PDF endpoints, request logging, body limits. |
| `backend/serve.py` | Mounts the built client over the API for single-origin serving. |
| `backend/db.py` | Engine creation, foreign-key enforcement, ordered SQL migration runner. |
| `backend/migrations/*.sql` | Append-only schema history (currently through `014_approved_exports.sql`). |
| `backend/deps.py` | Signed-in student lookup, ownership helpers, password hashing, request digests. |
| `backend/evidence.py` | Heading parser, project grouping, evidence levels, approved version of a snapshot. |
| `backend/match.py` | Role fit, ATS heuristic, keyword/format checks, readiness insights, job fit. |
| `backend/tailor.py` | Deterministic project ordering, spelling normalisation and duplicate removal. |
| `backend/review.py` | Review narrative and improved draft built from stored facts only. |
| `backend/roadmap.py` | Study-plan generation, progress and capacity-aware timeline. |
| `backend/documents.py` | PDF/DOCX text extraction, page and reviewed-document helpers. |
| `backend/catalog.py` | Taxonomy aliases, role packs and resource lookup. |
| `backend/data/` | Curated roles, skills, questions, jobs and learning resources. |
| `backend/routes/` | Feature routers: dashboard, review, jobs, interview, insights, catalog, AI. |
| `backend/llm.py` | Optional OpenAI-compatible calls with offline fallback. |
| `backend/job_sources.py` | Normalises licensed provider responses (Adzuna, JSearch, Jooble). |
| `backend/browser_smoke.py` | Headless Chrome journey against an isolated SQLite workspace. |
| `backend/acceptance*.py`, `backend/evaluate.py` | End-to-end acceptance programs and the labelled evaluation harness. |

## Data and migrations

SQLite is the default. The same SQL migrations run on PostgreSQL; `DATABASE_URL` selects the engine. Migrations are applied in filename order and recorded in the `migrations` table inside a transaction. New schema changes must be new files, never edits to an applied migration.

Tables cover students, sessions, profiles, analyses and revisions, evidence decisions, reviews, roadmaps, practice attempts and answers, jobs/saved jobs, applications and stage history, interview sessions, preparation plans, and approved exports. Approved exports store the generated PDF bytes plus the revision, template and selected sections, so a historical download is byte-stable even after later approvals.

## Authentication and isolation

Passwords use a random salt and scrypt. A random session token is hashed in the database and delivered as an HTTP-only cookie; `COOKIE_SECURE=true` marks it secure behind HTTPS. Every owned read, edit and download resolves the student from the session and scopes the query by owner. Cross-student access returns `404`, not another student's data. Mutating endpoints validate revisions where competing edits are possible. Request logging records method/path/status/timing without résumé text.

## Frontend

```text
src/
  main.tsx        shell, navigation, session bootstrap, page switching
  api.ts          typed API client, shared types, formatting helpers
  components.tsx  shared panels, empty/loading/error states, charts, tags
  style.css       design system, responsive rules, reduced-motion handling
  pages/
    Dashboard.tsx       readiness radar, journey, schedule, matches
    Prepare.tsx         upload/paste, section review, target selection
    Analysis.tsx        coverage, evidence, review, tailoring, export
    Roadmap.tsx         study plan and progress
    Practice.tsx        timed tests, results, analytics, question library
    Interview.tsx       question pack, drill timer, session log
    Jobs.tsx            matched openings and saved jobs
    Tracker.tsx         application pipeline, drag/drop, history
```

State is local to each page and reloaded from the API; the shell owns the current page, role and selected analysis. API responses are JSON except PDF downloads, which use raw `fetch` and blob URLs. Navigation, focus, empty states and alerts are implemented without an external router or UI framework.

## Invariants

- Evidence, role fit and practice scoring are computed by existing backend algorithms; UI work must not reimplement or "fix" them in the client.
- The master profile is never changed by tailoring, review approval or export.
- Approved PDFs are immutable and keyed by a hash of owner, analysis, revision, template and selected sections.
- External AI providers are optional; offline rules remain the source of truth and the UI labels which mode ran.
- Curated job and learning-resource links point at external sites; the app never scrapes or auto-submits.

## Phase 12 additions

- The dashboard endpoint now also returns planned interview sessions with their dates, so the client can merge them with application deadlines in one schedule panel.
- The export layout selector gained a third ReportLab layout, `professional` (centred header, accent rules, tighter margins). `standard` and `compact` output is unchanged, and the new layout uses the same approval and immutability rules.
- Shared loading/status patterns and a skip link improve keyboard and screen-reader flow; responsive breakpoints now include a 430px single-column tier.
- One curated learning-resource URL (a broken Baeldung microservices page) was replaced with the verified Spring microservices page. No new URLs or claims were added.

## Extension points

- **New role or skill:** add the pack/taxonomy entry in `backend/data/` or `backend/catalog.py`, then cover it with the catalogue tests.
- **New resource:** add a verified URL to `backend/data/resources.json`; the roadmap and preparation plan read it directly.
- **New API feature:** add a router under `backend/routes/`, register it in `backend/main.py`, and scope every query by the signed-in student.
- **New schema:** add a new numbered SQL migration and a regression test that runs it through `migrate()`.
- **New export layout:** extend the literal in `ExportSelection`, branch inside `checked_pdf`, and assert both PDF text and immutable bytes.

## Component & Data Flow Summary

*Source: `guides/SYSTEM_ARCHITECTURE.md`*

PlacementPilot uses an offline-first, local-first client-server architecture built with **React + TypeScript + Vite** on the frontend and **FastAPI + SQLAlchemy + SQLite** on the backend.

```mermaid
flowchart LR
  UI["React SPA (Vite / TypeScript)"] --> API["FastAPI REST API (/api/*)"]
  API --> DB[("SQLite / SQLAlchemy")]
  API --> PARSE["Resume & JD Parsers (evidence.py, requirements_parser.py)"]
  API --> MATCH["Evidence, ATS & Eligibility Engine (match.py, eligibility.py)"]
  API --> PLAN["Roadmap & Assessment Engine (roadmap.py, preparation.py, assessment.py)"]
  API --> JOBS["Job Discovery & Matching (opportunities.py, job_sources.py)"]
  API -. "Optional loopback" .-> OLLAMA["Local Ollama (qwen2.5:1.5b)"]
  JOBS -. "Optional public GET / keyed" .-> BOARDS["Greenhouse / Lever / Ashby / Adzuna / JSearch / Jooble"]
```

## Core Flows

### Student Workflow
```mermaid
flowchart TD
  A["Register / Sign In"] --> B["Upload PDF/DOCX/TXT Résumé"]
  B --> C["Review Sections & Career Fit"]
  C --> D["Target Role or JD Analysis"]
  D --> E["Eligibility + ATS + Skill Gaps"]
  E --> F["Study Roadmap & Timed Practice"]
  E --> G["Tailored PDF Export (Master Preserved)"]
  F --> H["Live Interview Coaching"]
  E --> I["Matched Jobs -> Application Tracker -> Dashboard"]
```

### AI Validation Flow
```mermaid
flowchart LR
  REQ["Task Request"] --> OLLAMA["qwen2.5:1.5b (Bounded Prompt)"]
  OLLAMA --> VAL{"Schema & Grounding Check"}
  VAL -- "Valid Index / Substring" --> OUT["AI-Assisted Output"]
  VAL -- "Invalid / Timeout / Offline" --> FALL["Deterministic Rules Fallback"]
```

For deeper module breakdowns, see `docs/ARCHITECTURE.md` and `docs/SCORING_METHODOLOGY.md`.
