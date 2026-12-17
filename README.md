# PlacementPilot

A local, single-college career-readiness workspace for students preparing for placements. One master profile powers tailored résumé analysis, an evidence-driven roadmap, timed mock tests, matched openings, an application tracker and a live mock-interview checklist.

Phase 1 began as a résumé–JD comparator. It is now a full vertical slice: analyse a role, see exactly which claims you can prove, turn the gaps into a study plan, test yourself under a server-enforced timer, find openings that fit, and practise with a human before the real interview.

The Analysis page includes evidence-based readiness, a project-to-skill evidence view and a readiness simulator with a cross-role comparison. The Generative AI Engineer role is available in the existing role selector. Live interview includes local written-answer feedback.

[Project report](docs/PROJECT_REPORT.md) · [Scoring methodology](docs/SCORING_METHODOLOGY.md) · [Architecture](docs/ARCHITECTURE.md) · [Deployment guide](docs/DEPLOYMENT_GUIDE.md) · [Verified tests](docs/TEST_REPORT.md) · [Implementation tracker](docs/IMPLEMENTATION_TRACKER.md)

## From upload to application

1. Open **Prepare** and upload a text-based PDF, DOCX or TXT, or paste your résumé.
2. Review the extracted sections. If the PDF parser missed a project, internship or metric, upload the supporting text or type it in **Add anything the parser missed**, then save.
3. Choose a role template or enter a company notice and target name.
4. Review the extracted requirements and select **Compare with my résumé**.
5. Inspect coverage, evidence and gaps for this target. You can record a correction before continuing.
6. Select **Continue to export**, approve any edits you want, check the final preview and download the tailored PDF.

Open **Analysis → Skill gaps** for a preparation plan tied to the saved target. Set your deadline and available hours, compare feasible strategies and inspect the project evidence behind each recommendation. Practice progress, hypothetical gains and actual résumé readiness are tracked separately. See the [Phase 5 QA report](PHASE_5_QA_REPORT.md) for the API contract, test results and timing measurements.

From the export screen, continue to the study plan, generate a roadmap, take a timed test, review the result and open interview prep. Matched jobs can be added to the application tracker. You can also enter a campus opportunity directly.

## What it does

- **Guided Prepare wizard** — add a résumé, pick a target and compare it with the evidence in three steps. The wizard replaces the old separate Master résumé and Targets pages; Analysis remains the results view and deep links still work.
- **Ranked role fit** — every role pack is scored against the saved résumé, so the student sees “your résumé suits Data Scientist X%” across all packs and can switch the target in one click.
- **Keyword fit plus evidence** - role fit is the share of the target's skills found in the full résumé text (the same thing a keyword-based ATS counts), weighted 3:1 for required versus preferred. Evidence is reported separately with levels 0–4 (none, listed, associated, demonstrated, detailed evidence) plus provenance, so a listed skill can raise the keyword score without pretending it is proven in a project.
- **Explainable ATS heuristic** — a separate matching layer splits readiness into **Format/Parse** and **Keyword match against the target**, with a concrete fix for every failing check. It is clearly labelled a heuristic, not a real ATS.
- **AI review with a rewritten résumé** — after comparing, the app lists plus points, negative points and specific edits, then builds a suggested résumé on screen and as a selectable-text PDF. It never invents employers, dates, metrics or technologies; coaching prompts stay in the review. The PDF preserves the résumé header and omits learning needs and editing instructions.
- **Tailored résumé and PDF** — approve only edits that are true to your experience; the master never changes. Phase 7 adds deterministic tailoring: existing projects are ranked by evidence for the selected target, existing skills are normalised and de-duplicated, and the review shows the before/after ATS estimate while readiness stays unchanged. You can restore the original order. Choose standard, compact or professional PDF layout; approved exports are immutable. See the [Phase 7 QA report](PHASE_7_QA_REPORT.md). The PDF keeps selectable text.
- **Roadmap** — ordered by role priority, with free resources, one mini project and a checkpoint per skill. Progress is tracked per step.
- **Timed mock tests** — 225 original questions across aptitude, core CS, role-specific technical, debugging and a new coding section (predict-output/fix-bug/complexity MCQs plus external judge links). A test never repeats a question, and unseen questions are served before repeats across attempts. The server owns the deadline and scoring; answers are revealed only after submit.
- **Matched jobs** — 53 curated openings across 45 companies scored against your proven skills, with official career links. An optional licensed live provider (Adzuna, JSearch or Jooble) can be enabled with environment keys; curated data needs no setup. PlacementPilot never scrapes LinkedIn or Naukri and never auto-submits an application.
- **Application tracker** — add a campus role or referral directly, or track a matched listing through a saved → applied → OA → interview → offer/rejected pipeline with notes per role.
- **Live interview prep** — a role-specific question pack and checklist, plus a deep link to the partner platform at [incruit.online](https://www.incruit.online/) and session logging.
- **Offline-first AI** — deterministic rules always produce the review, ATS explanations and polish suggestions. An OpenAI-compatible endpoint only upgrades wording when configured; without a key nothing leaves your machine.

## Run on your computer

On this Windows installation, double-click **Start Placement Pilot.cmd** in the project folder. It builds the client and starts the app at <http://127.0.0.1:8010>. Keep the terminal open while using the app. Press Ctrl+C to stop it.

For optional local AI, start the installed Ollama service with `ollama serve` if it is stopped. With `qwen2.5:1.5b` already installed, run `& '.\Start Placement Pilot.cmd' ollama` in PowerShell. The launcher supplies the loopback endpoint and model for this process. The standard launch uses rules when provider settings are unset. Live job refresh requires separate operator configuration in `.env.example`.

Create an account with your own email and password, then follow **Prepare**: upload or paste your résumé, check the extracted sections, choose the role that fits best, and compare it with a role template or a company's placement notice. Practice library offers local timed tests (including coding), linked exercises and interview FAQs.

The default SQLite file is `placement-local.db` beside this README. Back it up with the app stopped to preserve accounts and progress. The old `placement-demo.db` is separate. An explicit DATABASE_URL overrides the default.

For a fresh installation, install Python 3.14 and Node.js 24, then run:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
npm.cmd ci
& '.\Start Placement Pilot.cmd'
```

For live frontend development run `npm.cmd run dev` in a second terminal while the backend is running. Optional PostgreSQL configuration is in `.env.example` and `compose.yaml`. A multi-stage `Dockerfile` builds the client and serves it with FastAPI; `docker compose up --build` starts the app with PostgreSQL, though this path was not exercised in the local checkout.

## Optional AI configuration

AI is off by default. To enable it, export one of the supported key names before starting the server. Use any OpenAI-compatible base URL and model:

```powershell
$env:OPENAI_API_KEY = 'sk-...'
# or: $env:LLM_API_KEY = 'sk-...'
$env:OPENAI_BASE_URL = 'https://api.openai.com/v1'   # or any compatible endpoint
$env:OPENAI_MODEL = 'gpt-4o-mini'
```

`LLM_BASE_URL` and `LLM_MODEL` are accepted as aliases, and `LLM_MODEL` defaults to `gpt-4o-mini`. `GET /api/ai/status` reports whether a provider is configured. If the request fails, the API falls back to offline rules and labels the result accordingly.

The interview partner deep link uses `INTERVIEW_PLATFORM_URL` (default `https://www.incruit.online/`).

## Optional live jobs

The curated dataset works with zero setup. To merge licensed live listings, configure one provider before starting the server:

```powershell
# Adzuna needs both an app id and a key.
$env:JOBS_PROVIDER = 'adzuna'
$env:JOBS_APP_ID = '...'
$env:JOBS_API_KEY = '...'
# JSearch (RapidAPI) or Jooble need only the key.
# $env:JOBS_PROVIDER = 'jsearch'   # or 'jooble'
# $env:JOBS_COUNTRY = 'in'
# $env:JOBS_TTL_HOURS = '6'
```

Live results are cached in `imported_jobs`, appear only when **Include live jobs** is ticked, and are clearly tagged. The app talks only to providers that license their data; it never scrapes LinkedIn or Naukri. `GET /api/jobs` reports whether live import is enabled, and `POST /api/jobs/refresh` returns `422` until keys are configured.

## API overview

| Area | Endpoints |
| --- | --- |
| Auth | `POST /api/auth/{register,login}`, `POST /api/logout` |
| Workspace | `GET /api/workspace`, `GET/PUT /api/profile`, `GET /api/profile/insights`, `GET /api/profile/role-fit`, `GET /api/profile/recommend-role` |
| Parsing | `POST /api/upload`, `POST /api/parse/resume`, `POST /api/parse/target` |
| Analysis | `GET/POST /api/analyses`, `GET/PATCH /api/analyses/{id}`, `GET /api/analyses/{id}/insights`, `GET /api/analyses/{id}/pdf` |
| Review | `GET/POST /api/analyses/{id}/review`, `GET /api/analyses/{id}/resume.pdf` |
| Catalogue | `GET /api/roles`, `GET /api/roles/{id}`, `GET /api/skills`, `GET /api/resources/{skill}`, `GET /api/catalog` |
| Roadmap | `GET/POST /api/analyses/{id}/roadmap`, `GET /api/roadmaps`, `PATCH /api/roadmaps/{id}` |
| Practice | `GET /api/practice/meta`, `POST /api/practice/attempts`, `GET /api/practice/attempts/{id}`, `POST /api/practice/attempts/{id}/submit` |
| Jobs | `GET /api/jobs?live=true`, `GET /api/jobs/{id}`, `POST /api/jobs/{id}/save`, `POST /api/jobs/refresh` |
| Tracker | `GET/POST /api/tracker`, `PATCH/DELETE /api/tracker/{id}` |
| Interview | `GET /api/interview`, `POST /api/interview/sessions`, `PATCH /api/interview/sessions/{id}` |
| Dashboard / AI | `GET /api/dashboard`, `POST /api/ai/polish`, `GET /api/ai/status`, `GET /api/health` |

## Architecture and scoring

React 19 and TypeScript render the dashboard; FastAPI serves the API; SQLAlchemy runs parameterised queries against PostgreSQL, with SQLite as the local fallback using the same migrations and application logic. Passwords use a random salt and scrypt. An HTTP-only session cookie maps to an expiring hashed token, and every read, edit and download is scoped to the signed-in student. Revisions detect competing updates.

**`backend/evidence.py`** contains the heading parser, project grouping, evidence rules and edit proposals. The 365-entry versioned taxonomy (version 2) lives in backend/data/skills.json. The heading parser accepts common résumé headings in caps, with colons, or with the first item on the same line. A named skill in a specific project, experience or coursework activity earns 1 point; a mention alone earns 0.5; missing evidence earns 0. Required evidence is `100 × total points / distinct required skills`, and preferred evidence is computed independently. An empty group has no percentage. This original evidence score is unchanged by the newer matching layer.

Role fit uses keyword presence across the complete résumé text, so a missed heading (common with two-column PDFs) does not hide a skill the student really has. Matching tolerates joined or lightly misspelled names (`postgresSQL`, `sqllite`) but never turns `NoSQL` into `SQL`. Required skills are weighted 75% and preferred 25%; if the notice specifies only one group, that group receives the full weight. Evidence coverage stays a separate, stricter number. The local ATS-style score averages the format checklist and the percentage of target keywords found in the reviewed résumé. With no target keywords, only format is scored. Commercial ATS products use private rules, so the app also lets the student store the scores from another checker and shows the difference.

**`backend/match.py`** adds role fit, the ATS heuristic, skill rows and job/role fit. The ATS score is split into format/parse checks and keyword match against the selected target, and every failing check carries a fix. Related-skill partial credit is explainable and capped, so a résumé never earns full credit for a skill it only approaches. **`backend/review.py`** builds the plus/minus/edit list and the rewritten résumé from stored facts only; an optional LLM may reword it but cannot add claims. **`backend/tailor.py`** performs deterministic tailoring: evidence-ranked project order, catalogue-spelling normalisation, exact duplicate removal and a before/after ATS comparison. Its `order:`/`dedupe:` proposals reuse the approval workflow and only affect the target-scoped PDF. **`backend/roadmap.py`** turns gaps into ordered steps with resources and mini projects. Practice attempts are server-authoritative: questions and deadlines come from the server, unused questions are preferred, one test never repeats a question, and scoring happens on submit.

**`backend/main.py`** stores original text and reviewed sections, freezes the profile and target when an analysis is created, and records student decisions separately. Approved fact additions, suggested ordering and supported bullet edits are applied only when ReportLab generates the tailored PDF. Replacing a confirmation clears approval for its earlier wording.

Static content lives in `backend/catalog.py` (skills, aliases and related-skill credit) and `backend/data/` (`roles.json` with 37 role packs, `questions.json` with 225 original questions, `jobs.json` with 53 curated openings, `resources.json`). **`backend/llm.py`** centralises the optional OpenAI-compatible call, and **`backend/job_sources.py`** normalises Adzuna/JSearch/Jooble responses when keys are present. The app links to external practice and company pages instead of copying them. Job data is illustrative — always verify an opening on the company's official page.

## Interface and motion

The client uses an editorial green-and-cream design system built with plain CSS, SVG and small React hooks rather than a heavy animation library. The dashboard pairs an animated readiness radar with a six-signal breakdown, a practice-trend sparkline and a merged "Next up" schedule for application deadlines and planned mock interviews. Page changes stagger in, scores count up, rings and bars draw on mount, tracker cards can be dragged between stages, practice supports arrow keys and horizontal swipes, and the mobile sidebar closes with Escape, a backdrop tap or an edge swipe. A skip link, focus hand-off on page change, labelled navigation and a 430px single-column tier support keyboard and small-screen use. All motion collapses under `prefers-reduced-motion`.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m backend.acceptance
.\.venv\Scripts\python.exe -m backend.acceptance_v2
.\.venv\Scripts\python.exe -m backend.acceptance_v3
.\.venv\Scripts\python.exe -m backend.evaluate
.\.venv\Scripts\python.exe -m backend.browser_smoke
npm.cmd run build
```

`backend.browser_smoke` drives the compiled client in headless Chrome against a disposable SQLite workspace. Phase 12 ran it together with the suites above and the screenshots are described in `PHASE_12_QA_REPORT.md`.

`backend.acceptance` covers the Phase 1 journey: two students, all three evidence values, alias deduplication, missing requirements, persistence, stale revisions, private access, PDF and DOCX ingestion, unreadable and unsupported uploads, export approval and master preservation.

`backend.acceptance_v2` covers the preparation slice: role catalogue and insights, ATS checks, roadmap generation and progress, timed tests and scoring, job matching and saved jobs, the tracker, interview sessions, the dashboard, AI fallback and logout.

`backend.acceptance_v3` covers the Prepare upgrade: ranked keyword-based role fit, the split format/keyword ATS with fix hints, heading parsing and full-text keyword fallback, adding a missing detail and editing an existing bullet, storing an external checker comparison, the review and rewritten résumé PDF, revision invalidation, unique unseen-first questions, the coding section and the live-jobs switch staying off without keys.

The acceptance suites use a temporary SQLite database by default. Run the focused tests with python -m unittest backend.test_career_analysis and the labelled evaluation with python -m backend.evaluate in the project virtual environment. Set `PLACEMENT_TEST_DATABASE_URL` to a dedicated test PostgreSQL database to run them there. `npm.cmd run build` runs strict TypeScript checking and a production Vite build.

## Limits and honest boundaries

- Extraction is English-language and tuned to the included notices. Review uncommon skills, mixed required/preferred sentences, multi-column résumés and project grouping. On Windows with a local OCR language installed, uploads can recognize up to five image-only PDF pages. Other environments can use pasted text.
- Scores measure résumé evidence and practice performance, not hiring outcomes. Student confirmations are self-reported. The ATS panel is an explainable heuristic, not a real applicant-tracking system and not a prediction of shortlisting.
- The review and rewritten résumé are suggestions. Measurement questions appear in the review. The student can enter an observed result before regenerating the draft. Both PDF exports check for unfinished coaching placeholders from older reviews. The app never invents employers, dates, metrics or technologies.
- Deterministic tailoring only reorders, normalises spelling and removes exact duplicates. It never adds a missing target skill, and it never changes career readiness. Approved changes apply to one target; the master profile keeps its original order. Complex paraphrasing and DOCX export are intentionally not included.
- Jobs are curated examples by default. A licensed live provider can be enabled with keys, but availability and freshness depend on that provider. PlacementPilot never scrapes LinkedIn or Naukri, opens official company pages and never submits applications for you.
- The question bank is original. External coding practice is linked, not copied, and no user code is executed. A test draws without replacement; once a section's unseen pool is exhausted, older questions are reused.
- The app is intended for a local personal workspace. Public deployment needs environment-specific secret management, HTTPS, secure cookies, shared authentication abuse controls for multiple workers and operational review.
- The incruit.online integration is currently a deep link, prep checklist and session log. A deeper integration needs an API or agreed embed from the platform owner.

## Portfolio description

Built a React, TypeScript and FastAPI placement-preparation workspace with PostgreSQL-backed private accounts, explainable résumé–role matching, evidence-gated résumé PDF export, generated study roadmaps, server-timed mock tests, matched job openings and an application tracker.
