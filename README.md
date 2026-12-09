# PlacementPilot

A local student workspace for comparing a master résumé with a placement notice or a Java backend role template. Phase 1 covers evidence review, targeted follow-ups, approval of suggested edits and selectable-text PDF export.

## Start the demo on this computer

The project includes a compiled frontend and an installed Python virtual environment on this machine. Run these commands in PowerShell. SQLite keeps this quick demo usable without a database service. Data persists in placement-demo.db between runs.

```powershell
Set-Location -LiteralPath 'C:\Users\HP\Desktop\Placement Pilot'
$env:DATABASE_URL = 'sqlite:///./placement-demo.db'
.\.venv\Scripts\python.exe -m backend.demo
.\.venv\Scripts\python.exe -m uvicorn backend.serve:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Use Ctrl+C to stop the server. The two local demo accounts are **asha@demo.local** and **dev@demo.local**. Both use **DemoPlacement123!**. New students can create private accounts.

## Fresh Windows installation with PostgreSQL

Install Python 3.14, Node.js 24, and Docker Desktop with Linux containers, or supply an existing PostgreSQL database. From the project folder run the following. The first installation needs internet access for dependencies and the database image.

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

Open http://127.0.0.1:8000. For frontend development, run `npm.cmd run dev` in a second terminal and use the Vite URL. Vite proxies /api to port 8000. Rebuild before showing the compiled client. Set DATABASE_URL in .env for an existing server. The migration command applies pending numbered SQL files transactionally and demo seeding preserves existing profiles.

## Five-minute guide demonstration

1. Sign in as Asha. Open **Master résumé** and show her Java library tracker and SQL reporting evidence. Under **New target**, choose **Use demo internship**, **Extract requirements**, then **Save and compare**.
2. Show the required score of 66.7% and preferred coverage of 25%. Java and SQL each have a project excerpt. REST APIs is missing. Git earns half credit from the skills list. Spring Boot earns zero. Expand the target details to show the deadline and unknown eligibility.
3. Under REST APIs, choose **Review evidence**, then **Confirm experience**. For this synthetic profile enter “Built a REST endpoint to list overdue library loans.” Save. Required coverage becomes 100%. Compare the original and proposed statement. Approve it, download the PDF and select the new sentence. Reopen the master to show that the original is intact.
4. Sign out and repeat the same target with Dev. Choose **Mark as a learning need** for REST APIs. Required coverage stays at 66.7%. Reopen the saved analysis to show that the decision persists.
5. Show the role template selector or create a fresh notice. Students can correct extractions before saving. Every saved target version retains its source and reviewed profile snapshot.

## Architecture and scoring

React and TypeScript render the workspace. FastAPI handles uploads, authentication, extraction, decisions and export. SQLAlchemy runs parameterised queries against PostgreSQL. The local fallback uses the same migration and application logic on SQLite. Passwords use a random salt and scrypt. An HTTP-only session cookie maps to an expiring hashed token. Analysis reads, edits and downloads are scoped to the signed-in student. Revisions detect competing updates.

**backend/evidence.py** contains the skill catalogue, alias normalization, heading parser, evidence rules and edit proposals. A named skill in a specific project, experience or coursework activity earns 1 point. A mention alone earns 0.5. Missing evidence earns 0. Required coverage is 100 × total points / distinct required skills. Preferred coverage is computed independently. An empty group has no percentage. Eligibility is shown for manual verification. The score measures résumé evidence and makes no hiring prediction.

**backend/main.py** stores original text and reviewed sections, freezes both the profile and target when an analysis is created, and records the student's follow-up separately. Approved fact additions, suggested ordering and supported bullet edits are applied when ReportLab generates the PDF. Replacing a confirmation clears approval for its earlier wording.

All demo data and role definitions are synthetic and included in **backend/evidence.py**. No model, GPU, external AI service, or résumé transmission is required. The app is intended for a local demonstration. Public deployment needs environment-specific secret management, HTTPS, secure cookies, authentication abuse controls and operational review.

## Verification and limits

```powershell
.\.venv\Scripts\python.exe -m backend.acceptance
npm.cmd run build
```

The acceptance script uses a temporary SQLite database by default. Set PLACEMENT_TEST_DATABASE_URL to a **dedicated test PostgreSQL database** to run the same suite there. The suite creates synthetic accounts and analyses in that database. It verifies the two-student journey, all three evidence values, alias deduplication, missing requirements, persistence, stale revisions, private access, PDF and DOCX ingestion, unreadable and unsupported uploads, export approval and preservation of the master.

Extraction is English-language and tuned to Java backend notices. Review uncommon skills, mixed required/preferred sentences, multi-column résumés and project grouping. The extractors use headings, explicit aliases and activity verbs. A human should correct ambiguous results. DOCX tables are read after body paragraphs. Scans require pasted text. The simple PDF layout uses built-in fonts best suited to Latin text. Student confirmations are self-reported. Study plans, assessments, live openings and labelled evaluation metrics belong to later phases.

## Portfolio description

Built a React, TypeScript and FastAPI placement-preparation application with PostgreSQL-backed private workspaces, explainable skill matching, student-reviewed evidence and approval-based résumé PDF export.
