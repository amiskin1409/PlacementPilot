# College Demonstration Guide

## Demo Walkthrough

*Source: `guides/COLLEGE_DEMO_GUIDE.md`*

## Preparation
1. Launch in offline mode (`& '.\Start Placement Pilot.cmd'`) or with Ollama (`& '.\Start Placement Pilot.cmd' ollama`).
2. Use the synthetic résumés and JDs in `docs/demo/` (never real student data).

## 12-Minute Walkthrough
1. **Authentication & Privacy (1 min):** Register a fresh demo student account (`demo.student@example.invalid`). Explain local SQLite storage and account isolation.
2. **Résumé Upload & Career Fit (2.5 min):** Upload `docs/demo/01_strong_cs.txt`. Show section extraction, project separation, and **Recommended careers** (evidence-backed readiness vs listed-only skills).
3. **JD Analysis, ATS & Eligibility (2.5 min):** Paste `docs/demo/jd_backend_india.txt`. Highlight:
   - Required vs Preferred vs Waived requirements (`Docker is not required`).
   - Eligibility (`CGPA`, `Degree`, `Graduation year`) kept strictly separate from skill match.
   - Transparent ATS format + keyword checklist.
4. **Tailored PDF & Master Preservation (1.5 min):** Approve an edit, export a selectable PDF, and confirm the master résumé remains untouched.
5. **Roadmap, Practice & Interview (2 min):** Generate a 14-day roadmap, open Practice library (225 questions), and submit a short interview answer to show STAR gap coaching.
6. **Jobs & Tracker (2.5 min):** Open **Matched jobs**, filter by Bengaluru / Internship / Source, expand a card's match breakdown, save a job, add to **Tracker**, move it to `Interview`, and show the synchronized **Dashboard**.

## Contingency if Offline / No Ollama
- Everything except optional AI summary/ranking runs deterministically offline with zero degradation; the sidebar badge cleanly displays `Rules only`.

## Demo Accounts & Fixtures

*Source: `DEMO_GUIDE.md`*

1. Open Prepare. Paste a synthetic résumé with a Projects heading, a project name, a concrete implementation bullet and a separate stack line. Save the reviewed sections.
2. Enter a Generative AI Engineer Intern notice. Use Python, LangChain, LangGraph, RAG, FAISS and FastAPI as required skills and Docker, OpenRouter and Streamlit as preferred. Review the extracted requirements.
3. Compare the résumé. Open the readiness breakdown, inspect the weights and expand Evidence by project. Compare one stack mention with a demonstrated skill.
4. Simulate adding a missing skill. Observe keyword coverage, then open the evidence view to inspect the saved source. Generate the roadmap and open a recommended project for a gap.
5. Open Live interview, expand Practice a written answer and submit a concrete project example. Review the detected answer structure. Return to Analysis to preview the suggested résumé and export a PDF after approving truthful edits.

For a reproducible sample, use backend/test_career_analysis.py. The examples contain no personal résumé data.
