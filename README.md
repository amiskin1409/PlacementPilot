# PlacementPilot

A local, single-college career-readiness workspace for students preparing for placements. One master profile powers tailored résumé analysis, an evidence-driven roadmap, timed mock tests, matched openings, an application tracker and a live mock-interview checklist.

Phase 1 began as a résumé–JD comparator. It is now a full vertical slice: analyse a role, see exactly which claims you can prove, turn the gaps into a study plan, test yourself under a server-enforced timer, find openings that fit, and practise with a human before the real interview.

## What it does

- **Master profile** — upload or paste a résumé, correct the extracted sections, and keep one source of truth. Every target keeps its own tailored version.
- **Targets and analysis** — start from one of six role packs or paste a company notice. Review the extracted requirements, then compare them with the evidence in your profile.
- **Evidence, not keywords** — each required and preferred skill is scored as proven (1), mentioned (0.5) or missing (0). Partial credit can come from a related skill, and the reason is always shown.
- **Explainable role fit and ATS checks** — a separate matching layer adds role fit, ATS checks and prioritised gaps without changing the original evidence scores.
- **Tailored résumé and PDF** — approve only edits that are true to your experience; the master never changes. The PDF keeps selectable text.
- **Roadmap** — ordered by role priority, with free resources, one mini project and a checkpoint per skill. Progress is tracked per step.
- **Timed mock tests** — aptitude, core CS, role-specific technical and debugging questions from an original 66-question bank. The server owns the deadline and scoring; answers are revealed only after submit.
- **Matched jobs** — a curated 13-role demo dataset scored against your proven skills, with official company career links. PlacementPilot never auto-submits an application.
- **Application tracker** — a saved → applied → OA → interview → offer/rejected pipeline with notes per role.
- **Live interview prep** — a role-specific question pack and checklist, plus a deep link to the partner platform at [incruit.online](https://www.incruit.online/) and session logging.
- **Optional AI** — an OpenAI-compatible endpoint can rewrite a bullet when configured. Without a key, deterministic offline rules are used instead. Résumé data is never sent anywhere unless you configure a provider.

## Start the demo on this computer

The project includes an installed Python virtual environment on this machine. Run these commands in PowerShell. SQLite keeps the demo usable without a database service, and data persists in `placement-demo.db` between runs.

```powershell
Set-Location -LiteralPath 'C:\Users\HP\Desktop\Placement Pilot'
$env:DATABASE_URL = 'sqlite:///./placement-demo.db'
.\.venv\Scripts\python.exe -m backend.demo
.\.venv\Scripts\python.exe -m uvicorn backend.serve:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000> and use Ctrl+C to stop the server. The two demo accounts are **asha@demo.local** and **dev@demo.local**, both with **DemoPlacement123!**. New students can create private accounts; each account only sees its own workspace.

If you change the frontend, run `npm.cmd run build` before showing the compiled client. For live frontend development, run `npm.cmd run dev` in a second terminal and open the Vite URL; Vite proxies `/api` to port 8000.

## Fresh Windows installation with PostgreSQL

Install Python 3.14, Node.js 24, and Docker Desktop with Linux containers, or supply an existing PostgreSQL database. The first installation needs internet access for dependencies and the database image.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
npm.cmd ci
npm.cmd run build
Copy-Item .env.example .env
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m backend.db
.\.venv\Scripts\python.exe -m backend.demo
.\.venv\Scripts\python.exe -m uvicorn backend.serve:app --host 127.0.0.1 --port 8000
```

Set `DATABASE_URL` in `.env` for an existing server. Migration `backend.db` applies pending numbered SQL files transactionally, and demo seeding preserves existing profiles.

## Ten-minute demonstration

1. Sign in as **Asha**. **Master résumé** already holds her Java library tracker and SQL reporting evidence. Under **Targets**, choose a role pack or **Use demo internship**, then **Extract requirements** and **Save and compare**.
2. On the analysis page, required coverage is **66.7%** and preferred coverage **25%** for the demo internship. Java and SQL each have a project excerpt. REST APIs is missing. Git earns half credit from the skills list; Spring Boot earns zero. Expand the target details to show the deadline and unknown eligibility.
3. Open **Evidence**, choose **Confirm real experience** for REST APIs and enter something you could defend, such as “Built a REST endpoint to list overdue library loans.” Save. Required coverage becomes 100%. Approve the proposed statement on **Tailored résumé** and download the PDF; the new sentence stays selectable. Reopen the master to show it is unchanged.
4. Open **Roadmap** and generate a plan. Move a step to **In progress** or **Done** and watch progress update on the dashboard.
5. Open **Mock tests**, choose sections, start the timer and submit. Review the per-topic breakdown — weak topics feed the next roadmap generation.
6. Open **Matched jobs**, filter by role and fit, save an opening, then **Apply on official site** to confirm the app only deep-links to the company. Use **Add to tracker** to record the role as saved; it becomes applied only after you submit on the company site.
7. Open **Tracker**, move the application across the pipeline and add a note. Open **Live interview**, check the prep list and open incruit.online to book a demo.
8. Sign out and repeat the same target as **Dev**, choosing **Mark as a learning need** for REST APIs. Required coverage stays at 66.7%, and reopening the analysis shows the decision persisted.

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

## API overview

| Area | Endpoints |
| --- | --- |
| Auth | `POST /api/auth/{register,login}`, `POST /api/logout` |
| Workspace | `GET /api/workspace`, `GET/PUT /api/profile`, `GET /api/profile/insights`, `GET /api/profile/recommend-role` |
| Parsing | `POST /api/upload`, `POST /api/parse/resume`, `POST /api/parse/target` |
| Analysis | `GET/POST /api/analyses`, `GET/PATCH /api/analyses/{id}`, `GET /api/analyses/{id}/insights`, `GET /api/analyses/{id}/pdf` |
| Catalogue | `GET /api/roles`, `GET /api/roles/{id}`, `GET /api/skills`, `GET /api/resources/{skill}`, `GET /api/catalog` |
| Roadmap | `GET/POST /api/analyses/{id}/roadmap`, `GET /api/roadmaps`, `PATCH /api/roadmaps/{id}` |
| Practice | `GET /api/practice/meta`, `POST /api/practice/attempts`, `GET /api/practice/attempts/{id}`, `POST /api/practice/attempts/{id}/submit` |
| Jobs | `GET /api/jobs`, `GET /api/jobs/{id}`, `POST /api/jobs/{id}/save` |
| Tracker | `GET/POST /api/tracker`, `PATCH/DELETE /api/tracker/{id}` |
| Interview | `GET /api/interview`, `POST /api/interview/sessions`, `PATCH /api/interview/sessions/{id}` |
| Dashboard / AI | `GET /api/dashboard`, `POST /api/ai/polish`, `GET /api/ai/status`, `GET /api/health` |

## Architecture and scoring

React 19 and TypeScript render the dashboard; FastAPI serves the API; SQLAlchemy runs parameterised queries against PostgreSQL, with SQLite as the local fallback using the same migrations and application logic. Passwords use a random salt and scrypt. An HTTP-only session cookie maps to an expiring hashed token, and every read, edit and download is scoped to the signed-in student. Revisions detect competing updates.

**`backend/evidence.py`** contains the skill catalogue, alias normalisation, heading parser, evidence rules and edit proposals. A named skill in a specific project, experience or coursework activity earns 1 point; a mention alone earns 0.5; missing evidence earns 0. Required coverage is `100 × total points / distinct required skills`, and preferred coverage is computed independently. An empty group has no percentage. This original score is unchanged by the newer matching layer.

**`backend/match.py`** adds role fit, ATS checks, skill rows and job/role fit. Related-skill partial credit is explainable and capped, so a résumé never earns full credit for a skill it only approaches. **`backend/roadmap.py`** turns gaps into ordered steps with resources and mini projects. Practice attempts are server-authoritative: questions and deadlines come from the server, and scoring happens on submit.

**`backend/main.py`** stores original text and reviewed sections, freezes the profile and target when an analysis is created, and records student decisions separately. Approved fact additions, suggested ordering and supported bullet edits are applied only when ReportLab generates the tailored PDF. Replacing a confirmation clears approval for its earlier wording.

Static content lives in `backend/catalog.py` (skills, aliases and related-skill credit) and `backend/data/` (`roles.json`, `questions.json`, `jobs.json`, `resources.json`). The question bank and demo jobs are original and curated; the app links to external practice and company pages instead of copying them. Job data is illustrative — always verify an opening on the company's official page.

## Interface and motion

The client uses an editorial green-and-cream design system built with plain CSS, SVG and small React hooks rather than a heavy animation library. The dashboard pairs an animated readiness radar with a six-signal breakdown and a practice-trend sparkline; sign-in and interview pages use hand-authored SVG scenes. Page changes stagger in, scores count up, rings and bars draw on mount, tracker cards can be dragged between stages, practice supports arrow keys and horizontal swipes, and the mobile sidebar closes with Escape, a backdrop tap or an edge swipe. All motion collapses under `prefers-reduced-motion`.

## Verification

```powershell
.\.venv\Scripts\python.exe -m backend.acceptance
.\.venv\Scripts\python.exe -m backend.acceptance_v2
npm.cmd run build
```

`backend.acceptance` covers the Phase 1 journey: two students, all three evidence values, alias deduplication, missing requirements, persistence, stale revisions, private access, PDF and DOCX ingestion, unreadable and unsupported uploads, export approval and master preservation.

`backend.acceptance_v2` covers the new slice: role catalogue and insights, ATS checks, roadmap generation and progress, timed tests and scoring, job matching and saved jobs, the tracker, interview sessions, the dashboard, AI fallback and logout.

Both suites use a temporary SQLite database by default. Set `PLACEMENT_TEST_DATABASE_URL` to a dedicated test PostgreSQL database to run them there. `npm.cmd run build` runs strict TypeScript checking and a production Vite build.

A headless Playwright smoke test walks the compiled client at desktop and mobile widths. It covers demo sign-in, the dashboard charts, the profile ATS preview, target analysis, roadmap generation, timed practice with keyboard and swipe navigation, matched-job tracking, kanban drag-and-drop, the interview illustration, the mobile sidebar with Escape and edge swipe, and reduced-motion rendering. It is not committed because it needs Playwright; run it against the demo server when verifying a UI change.

## Limits and honest boundaries

- Extraction is English-language and tuned to the included notices. Review uncommon skills, mixed required/preferred sentences, multi-column résumés and project grouping. Scans require pasted text.
- Scores measure résumé evidence and practice performance, not hiring outcomes. Student confirmations are self-reported.
- Jobs are a seeded demo dataset, not a live feed. PlacementPilot opens official company pages and never submits applications for you.
- The question bank is original. External coding practice is linked, not copied, and no user code is executed.
- The app is intended for a local demonstration. Public deployment needs environment-specific secret management, HTTPS, secure cookies, authentication abuse controls and operational review.
- The incruit.online integration is currently a deep link, prep checklist and session log. A deeper integration needs an API or agreed embed from the platform owner.

## Portfolio description

Built a React, TypeScript and FastAPI placement-preparation workspace with PostgreSQL-backed private accounts, explainable résumé–role matching, evidence-gated résumé PDF export, generated study roadmaps, server-timed mock tests, matched job openings and an application tracker.
