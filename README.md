# PlacementPilot

An offline-first, privacy-preserving placement readiness, skill gap analysis, career preparation, and job discovery platform for engineering students.

## Problem Statement

Engineering students preparing for campus and off-campus placements often rely on fragmented portals, opaque commercial ATS scanners that reward keyword stuffing, and cloud chatbots that risk exposing personal resumes or fabricating qualifications. PlacementPilot unifies resume parsing, evidence-backed readiness scoring, Indian academic eligibility checks, adaptive study planning, mock assessments, interview coaching, live public job feeds, and application tracking inside a single local-first workspace.

## Key Features

- **Resume Parsing & Version Management:** Upload PDF, DOCX, or TXT resumes with two-column reading-order repair, structured section editing, and named resume versions (`resume_versions`) that never overwrite your master profile.
- **Evidence-Based Skill Matching:** Separates **Demonstrated** project/experience skills (`1.0` credit) from **Listed-only** keywords (`0.5`), **Related** skills requiring verification (`0.17`), and **Missing** skills (`0.0`), with boundary-safe disambiguation (`Java` vs `JavaScript`, `C` vs `C++` vs `C#`, `React` vs `React Native`, `Spring` vs `Spring Boot`).
- **Transparent ATS Checklist & Career Comparison:** Keeps structural formatting, keyword coverage (`3x` weight on mandatory skills), academic eligibility (CGPA, degree, graduation year, backlogs, service bonds), and readiness scores distinct. Compare up to 3 careers side-by-side across 37 built-in role packs.
- **Adaptive Learning Roadmap:** Schedules prerequisite-ordered study tasks greedily within your available study days and weekly hours.
- **Mock Assessments & Interview Coaching:** 225 unique questions across Aptitude, Coding, Core CS, Debugging, and Role-Specific tracks with server-enforced timing and STAR-rubric (`Context`, `Action`, `Outcome`) interview feedback.
- **Job Discovery & Application Tracker:** 47 curated Indian opportunities plus optional unauthenticated public ATS feeds (Greenhouse, Lever, Ashby), 10-stage Kanban tracker, tailored `reportlab` PDF export, and RFC 5545 `.ics` calendar export.
- **Optional Local AI (`Ollama`):** Works 100% offline by default. When configured with local `qwen2.5:1.5b` (`http://127.0.0.1:11434/v1`), provides grounded summary selection, wording polish, requirement hints, interview follow-ups, and a Placement Assistant without sending student data to external clouds.

## Technology Stack

- **Frontend:** React 19, TypeScript, Vite 7, Lucide Icons
- **Backend:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy Core, Pydantic v2
- **Database:** SQLite (`placement-local.db` default) or PostgreSQL (`DATABASE_URL`) with migrations `001`–`015`
- **Document Processing:** `pypdf`, `python-docx`, `reportlab`, `httpx`
- **Optional Local AI:** Ollama (`qwen2.5:1.5b` loopback endpoint)

## Local Installation & Startup

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm
- Optional: [Ollama](https://ollama.com/) with `ollama pull qwen2.5:1.5b`

### Setup (Cross-Platform)
```bash
python -m venv .venv
# Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
# macOS/Linux: .venv/bin/python -m pip install -r requirements.txt
npm ci
npm run build
```

### One-Click Windows Launchers
- **First-time setup:** Run `Setup Placement Pilot.cmd`
- **Offline rules-only mode (`http://127.0.0.1:8010`):** Run `Start Placement Pilot.cmd`
- **Local Ollama AI mode (`qwen2.5:1.5b`):** Run `Start Placement Pilot AI.cmd`
- **Diagnostics:** Run `Check Placement Pilot.cmd`

### Configuration (`.env`)
Copy `.env.example` to `.env` if customizing:
- `DATABASE_URL`: Defaults to local SQLite (`placement-local.db`); supports PostgreSQL URLs.
- `LLM_BASE_URL` / `LLM_MODEL`: Set to `http://127.0.0.1:11434/v1` and `qwen2.5:1.5b` for local Ollama.
- `JOBS_PROVIDER`: Comma-separated public ATS adapters (`greenhouse`, `lever`, `ashby`) and board tokens (`JOBS_GREENHOUSE_BOARDS`, `JOBS_LEVER_BOARDS`, `JOBS_ASHBY_BOARDS`).

## Testing & Verification

```bash
npm run build
python -m pip install -r requirements-test.txt
python -m pytest -p no:cacheprovider -q -rs
python -m backend.acceptance
python -m backend.acceptance_v2
python -m backend.acceptance_v3
python -m backend.evaluate
```

## Privacy, Limitations & Future Scope

- Student resumes and target analyses stay in your local database; optional public job board fetches send zero personal data.
- Local `1.5B` models are restricted to grounded index/span selection and fall back deterministically to rules when unavailable.
- PlacementPilot never auto-submits job applications and its internal ATS checklist is educational guidance, not an exact replica of commercial ATS vendors.
- **Future Scope:** Deeper institution-level placement cell dashboards, additional regional job board adapters, and expanded coding/system-design question banks.

## Documentation

See the full documentation index in [docs/README.md](docs/README.md):
- [Installation Guide](docs/guides/INSTALLATION.md)
- [User Guide](docs/guides/USER_GUIDE.md)
- [Optional Local AI Setup](docs/guides/AI_SETUP.md)
- [Live Job Providers](docs/guides/JOB_PROVIDERS.md)
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md)
- [Database Schema](docs/architecture/DATABASE_SCHEMA.md)
- [API Reference](docs/architecture/API_REFERENCE.md)
- [Deployment Guide](docs/deployment/DEPLOYMENT.md)
- [Testing Guide](docs/guides/TESTING.md)
