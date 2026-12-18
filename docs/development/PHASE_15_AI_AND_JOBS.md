# Development Phase 15: Optional Local AI & Job Discovery

## Phase 15 Implementation Plan

*Source: `development/PHASE_15_IMPLEMENTATION_PLAN.md`*

## 15A · Optional AI assistance

Ship the existing rules-only workflow as the default. A student should be able to complete every task with the network disconnected. The first optional experiment should reuse the existing OpenAI-compatible HTTP client with a local model. A hosted experiment is lower priority.

| Task | Existing foundation | Proposed increment and acceptance condition |
| --- | --- | --- |
| Improve a résumé | Review and tailoring build edits from stored evidence. The wording helper can select local alternatives by index. | Show a before/after diff linked to the source bullet. Require approval for export. Reject new employers, dates, quantities and skills without evidence. Preserve the master copy. |
| Extract a job description | The import preview and requirement review already separate required and preferred skills. | Have the model nominate exact quoted spans and catalogue IDs. Validate each span against the notice, keep ambiguous experience or degree requirements pending and let the student correct them before matching. |
| Coach an interview | Prep packs and answer feedback already work offline. The interview route can use a model to select a next coaching step. | Connect the step to a specific missing part of the answer and a reviewed target requirement. Use synthetic answers to test relevance and avoid inferring hiring outcomes. |
| Recommend learning | Preparation and roadmap already choose tasks using skill evidence, time budgets and prerequisites. | Explain or rank a shortlist of existing activity IDs. Validate membership and prerequisites. The planner retains authority over hours, completion and readiness credit. |

**Runtime choices.** Start with the Apache-2.0 Qwen2.5-1.5B-Instruct weights via local Ollama. A larger Qwen2.5-7B-Instruct profile can be evaluated on machines with sufficient RAM. Measure latency, memory and JSON validity on the target college laptop before choosing a default. Model downloads and storage are optional setup costs. Configure a server-side loopback endpoint such as `LLM_BASE_URL=http://127.0.0.1:11434/v1`, set `LLM_MODEL` to the installed tag and use the existing per-task overrides. Local compatibility is a subset of the OpenAI API and needs a contract test. [Ollama compatibility](https://docs.ollama.com/api/openai-compatibility) · [Small model and licence](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) · [Larger model](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)

**Optional hosted evaluation.** Gemini offers a free tier for eligible projects. Some projects require verification. Limits vary by account and model and are shown in AI Studio. Keep billing disabled, stop when the free quota is exhausted and skip this option wherever registration requires a payment method. Unpaid-service data terms and the age restrictions make synthetic, nonpersonal prompts the appropriate evaluation input. Confirm endpoint compatibility and current terms before enabling a provider. [Billing](https://ai.google.dev/gemini-api/docs/billing) · [Quotas](https://ai.google.dev/gemini-api/docs/rate-limits) · [Terms](https://ai.google.dev/gemini-api/terms)

**Implementation sequence.** First document the actual task routes and provider status alongside the README and environment example. Then add a per-request preview and consent step for any remote task. Keep credentials server-side and send only the selected, redacted evidence. Treat résumé and notice text as data. Validate structured outputs before displaying them. Record task, fallback reason and elapsed time without retaining prompts in logs.

Reuse the limits in `backend/llm.py` (12 calls per session and 60 globally per minute per process, two attempts, a 20-second budget, 512 output tokens and a 64 KiB response cap). Use the existing revision-scoped review and bounded interview caches as patterns. For new results, key a bounded cache by owner, evidence revision, task, model and prompt version. Invalidate on edits and deletion. Show the offline result on timeout, missing model, quota exhaustion or invalid output. Mock those cases, cross-user cache isolation and fabricated claims in CI. Compare local output with the rules-only evaluation before offering it to students.

## 15B · Job listings

`backend/job_sources.py` already fetches Adzuna, RapidAPI JSearch or Jooble with configured credentials. The jobs routes expose an explicit refresh and cached results. `backend/opportunities.py` already normalizes fixtures and owner imports, canonicalizes URLs, deduplicates opportunities and scores preferences and evidence. Extend this path so save, application links and tracker history continue to refer to the same opportunity.

| Source | Decision for a college deployment |
| --- | --- |
| Employer career boards | Pilot one employer-approved Greenhouse board. Published job-board GET endpoints support unauthenticated retrieval and supply the employer application URL. Confirm the employer permits the intended display and retention. Document the board identifier and attribution. Public access alone does not establish syndication rights. Use an official careers link for other employers. [Job Board API](https://docs.greenhouse.io/job-board.html) |
| JSearch | The direct provider advertises 200 requests per month with a hard cap and no card on its free plan. The current adapter uses RapidAPI, which has separate subscription and transfer conditions. A future direct adapter needs its own host, authentication and contract fixtures. Verify display and caching rights before distributing results. [Direct provider pricing and integration](https://www.openwebninja.com/api/jsearch) |
| Adzuna | Existing adapter uses country, app ID and key. Validate India support and permitted attribution, cache duration and volume for the issued key. The public overview confirms the credentials and search API. A no-card entitlement and applicable quota were not established. [Developer overview](https://developer.adzuna.com/overview) |
| Jooble | Existing adapter uses a key. The official site requires an access request with contact details. Leave disabled until the operator confirms India coverage, usage terms and quota. [REST API access](https://jooble.org/api/about) |

**Coverage pilot.** Use documented feeds and manually supplied notices. Search India with Bengaluru and Bangalore aliases. Separate city, country, hybrid, on-site and remote eligibility, including India-only remote roles. Mark missing location or remote eligibility as unknown. Evaluate internship, graduate, fresher and entry-level results separately. Record the date, provider, distinct active listings, duplicates and valid employer links for each segment before advertising coverage.

**Ingestion and delivery.** Refresh on demand, cache by provider, normalized role and location, respect provider retention limits and back off on 429. Keep source ID, employer, attribution, posting date, last-seen time, expiry and application URL. Reuse provider ID and canonical URL dedupe, retaining separate requisitions for the same title. A failed or partial refresh cannot establish closure. Suppress confirmed closed or expired listings from new recommendations while preserving saved tracker history. Show last refresh and stale state. Keep curated examples visibly labelled and manual imports owner-scoped when offline.

**Matching and tests.** Rank with existing skill evidence and user preferences. Require explicit source evidence for degree, experience or eligibility exclusions. Show missing requirements and unknowns separately. A user opens the attributed listing and chooses whether to add it to the tracker. Test aliases, conflicting locations, internships with experience requirements, unknown eligibility, duplicate IDs and URLs, expired and withdrawn jobs, malformed links, repeated saves, timeouts, quota exhaustion and offline startup using synthetic fixtures. Release the employer-board pilot first. Add a keyed provider only if its written terms, measured coverage and zero-cost operation justify the maintenance.

## Phase 15A — Optional Local AI Assistance

*Source: `development/PHASE_15A_AI_REPORT.md`*

Date: 2026-12-17\
Branch: `feature/phase-15-ai`\
Scope: Phase 15A optional AI assistance in `PHASE_15_IMPLEMENTATION_PLAN.md`\
Data used: synthetic fixtures only (no real student data)\
Provider used for live verification: local Ollama `qwen2.5:1.5b` at `http://127.0.0.1:11434/v1` (loopback only, no API key, no paid/cloud AI, no model download performed during this work).

## 1. Summary

Verified the existing Phase 15A AI paths against the installed local Ollama model and fixed verified defects in the optional-AI backend:

- Hardened the AI client to parse Markdown-fenced JSON objects, reject malformed/incomplete/non-object JSON, retry without `response_format` when a compatible server rejects JSON schema, and log only task/failure/timing metadata (never prompts).
- Added explicit zero-based `index` descriptors to wording, summary, feedback, and interview-ordering prompts so the small local model selects valid local indices rather than hallucinating indices.
- Implemented the missing Phase 15A **learning recommendations** endpoint (`POST /api/ai/learning`): the planner selects activities and owns hours/completion/readiness; the model may only rank an existing shortlist by index, with strict membership, permutation, style, and prerequisite validation.
- Added a bounded, TTL-limited learning cache keyed by owner, analysis, revision, snapshot fingerprint, prompt version, model/base, preferences hash, and shortlist hash; stale entries are purged on edits, account deletion clears cached entries, and ownership lookup gates every request.
- Added focused regression tests in `backend/test_phase15a.py`.

The offline rules-only workflow remains the default and completed the full synthetic verification journey with no provider configured.

## 2. Files created / modified

### Created

- `PHASE_15A_AI_REPORT.md` — this handover report.
- `backend/test_phase15a.py` — 6 focused Phase 15A tests: fenced/invalid/incomplete JSON, schema retry, learning index/prerequisite validation, offline fallback, cache hit/isolation/edit invalidation/account deletion, auth and cross-user isolation.

### Modified

- `backend/llm.py` — Markdown-fence JSON object parser, strict object-only validation, `response_format` schema support with graceful downgrade, structured fallback/success logging with elapsed ms and no prompt text, explicit index descriptors for wording selection, added `learning` to per-task model routing (`LLM_MODEL_LEARNING` supported).
- `backend/evidence.py` — summary suggestion uses explicit indexed descriptors and validates strict index output; selected text remains composed only from reviewed local lines.
- `backend/routes/ai.py` — hardened requirement-hint validation and added the validated, cached `POST /api/ai/learning` endpoint plus `clear_owner_cache`.
- `backend/routes/interview.py` — feedback hint prompt sends indexed hint descriptors; model may only select one local hint index.
- `backend/interview_prep.py` — question-ordering prompt includes explicit indices; model may only reorder existing local questions.
- `backend/main.py` — account deletion clears cached AI learning results for that owner.

### Preserved unrelated work

- Untracked pre-existing files were left untouched: `FINAL_CLEAN_RELEASE_REPORT.md`, `OVERNIGHT_PROGRESS.md`, `css_changes.txt`.
- No Jobs implementation files, no frontend files, no scoring/business rules, no committed `.env`/configuration files and no branch/commit/push operations were changed.

## 3. Endpoints and configuration

### Real local configuration used (process-scoped only)

```text
LLM_BASE_URL=http://127.0.0.1:11434/v1
LLM_MODEL=qwen2.5:1.5b
OPENAI_API_KEY / LLM_API_KEY = unset
```

Ollama reported `ollama version is 0.40.22` and installed model `qwen2.5:1.5b`. No permanent environment or repository configuration change was made. `LLM_BASE_URL` is accepted only on loopback HTTP or HTTPS (`safe_endpoint`), and credentials remain server-side.

### AI-related endpoints

| Endpoint | Auth | Behaviour |
| --- | --- | --- |
| `GET /api/ai/status` | No | Reports enabled/provider/model from server environment (`llm` or `rules`). |
| `POST /api/ai/polish` | Student | Rules produce local before/after edits; optional model may select eligible local edit indices only. |
| `POST /api/ai/requirements` | Student | Offline mode returns `offline`; with provider returns validated verbatim spans (`hybrid`) or `fallback`. |
| `POST /api/profile/summary-suggestion` | Student | Returns an unsaved, approval-required summary assembled from reviewed local candidate lines; `503` when no provider or no valid suggestion. |
| `POST /api/interview/feedback` | Student | Deterministic rubric/signals; optional model may pick one existing local coaching hint by index. |
| `GET /api/interview?role=...` | Student | Deterministic questions; optional model may reorder existing questions by index only. |
| `GET/POST /api/analyses/{id}/review` | Student | Builds review/diff; optional model may select local wording edits; source and master profile remain unchanged. |
| `POST /api/ai/learning` **(new)** | Student | Body `{analysis_id, revision}`. Planner computes current preparation plan; optional model ranks up to 8 existing primary-plan activity IDs by index; validates membership/permutation/prerequisites; falls back to planner order. |

Client limits remain: 12 provider calls per student session, 60 calls per minute per process, two attempts for retryable statuses, 20-second overall budget, 512 output tokens, 64 KiB response cap, and no prompt logging.

## 4. Real Ollama verification (synthetic data)

Verification was run in a temporary SQLite database using synthetic résumé/job/answer fixtures. `ollama stop qwen2.5:1.5b` was used before cold measurements so cold timings include model reload. All checks below are from the real local Ollama run.

### 4.1 Inputs used

Synthetic résumé (saved as reviewed master) included Python/Java/React/FastAPI/SQL/PostgreSQL/Docker/Git, synthetic projects including a wordy bullet `"I built a Python service in order to test 12 synthetic cases."`, and no real personal details.

Synthetic job notice required `Python`, `SQL`, `REST APIs`, `FastAPI`; preferred `Docker`, `Kubernetes`, `NimbusWidget`, `Git`; included the waived clause `"Docker is not required."` and an unresolved clause `"Work across customer operations using NimbusWidget"`.

Synthetic interview question: `"Two requests try to reserve the last seat. How would you prevent a double booking?"` with answer `"When two requests arrived, I thought about the problem and we discussed options carefully with the team."` (missing action/outcome details).

Synthetic polish input:

```json
["I built a Python service in order to test 12 synthetic cases.",
 "I was responsible for building a React dashboard for 3 synthetic views.",
 "I hope to learn Kubernetes."]
```

### 4.2 Offline rules-only checks

- `POST /api/parse/target` status `200`:
  - `required`: `["Python", "SQL", "REST APIs", "FastAPI"]`
  - `preferred`: `["Docker", "Kubernetes", "NimbusWidget", "Git"]`
  - `review`: `["Build backend services using Python", "Docker is not required."]`
  - `eligibility`: `["Bachelor's degree in Computer Science."]`
  - This confirms required/preferred separation and waiver handling happen offline before/without AI.
- With provider env removed: status `{"enabled": false, "provider": "rules"}`, polish returned `provider: "rules"` in `0.007s`, requirements returned `mode: "offline"`, feedback returned `provider: "rules"`, learning returned `provider: "rules"` in `0.058s`, and summary-suggestion returned `503` (AI-only draft endpoint; judged/empty-state UI should remain usable offline).

### 4.3 Real model inputs/outputs observed

**Polish (`POST /api/ai/polish`)** — cold `provider: "llm"`:
- `"I built a Python service in order to test 12 synthetic cases."` → `"Built a Python service to test 12 synthetic cases."`
- `"I was responsible for building a React dashboard for 3 synthetic views."` unchanged (not eligible).
- `"I hope to learn Kubernetes."` unchanged (aspirational line not rewritten or fabricated).
- Warm second example: `"I designed a PostgreSQL schema in order to store 50 synthetic loan records."` → `"Designed a PostgreSQL schema to store 50 synthetic loan records."`; `"I wrote a Python scheduler..."` → `"Wrote a Python scheduler..."`.

**Summary suggestion (`POST /api/profile/summary-suggestion`)** — cold/warm `provider: "llm"`:
- Text: `"Campus Library Tracker Built a FastAPI service for library loans that reduced lookup time from 3 minutes to 10 seconds."`
- Sources returned were the exact reviewed local lines `["projects", "Campus Library Tracker"]` and `["projects", "Built a FastAPI service for library loans that reduced lookup time from 3 minutes to 10 seconds."]`.
- `requires_approval: true`; no new facts/skills were generated.

**Job requirement hints (`POST /api/ai/requirements`)** — both runs `mode: "hybrid"`:
- Cold: `NimbusWidget` clause → `"customer operations"`; Python/FastAPI clause → `"backend services"`; communication clause → `"communication"`; waived `"Docker is not required."` produced no suggestion.
- Warm second example: `"Deploy services with Kubernetes or Docker"` → `"Kubernetes"`; documentation clause no suggestion.
- All accepted spans were exact substrings of their source clause and no waived clause was promoted. Two cold spans were broad phrases rather than canonical skill names; they remain review hints, not automatically accepted skills (see limitations).

**Interview coaching (`POST /api/interview/feedback`)** — both runs `provider: "llm"`:
- SQL double-booking answer: first suggestion `"Explain one action you personally took."`; rubric skill `SQL`; hints tied to missing action/outcome and local rubric concepts.
- Warm second answer (dependency timeout): first suggestion `"Explain one action you personally took."`; rubric skill `Testing`.
- No hiring outcome, new claim, or student answer text was sent to the model.

**Interview prep (`GET /api/interview?role=...`)**:
- Cold software-engineer run: `ai: {enabled: true, used: false}` after model output failed validation → deterministic local question list returned.
- Warm ml-engineer second example: `ai: {enabled: true, used: true}`; returned questions remained the same local question set (no project/fact invention).

**Résumé review (`GET/POST /api/analyses/{id}/review`)**:
- Cold and warm runs `provider: "llm"`.
- Diff linked source bullet: `"I built a Python service in order to test 12 synthetic cases."` → `"Built a Python service to test 12 synthetic cases."`; source line existed in the synthetic résumé/master, and rewritten project lines preserved the other reviewed lines.
- Master profile raw text remained byte-for-byte equal to the uploaded synthetic résumé after review generation.

**Learning recommendations (`POST /api/ai/learning`, new)**:
- Cold and uncached warm runs `provider: "llm"`; cached repeat `provider: "llm"` in `0.010s`.
- Returned planner-owned activities: `activity_id: "rest-apis"` (`skill: "REST APIs"`, `hours: 10`, `gain: 17.1`, mandatory) then `activity_id: "sql"` (`skill: "SQL"`, `hours: 3`, `gain: 7.2`, mandatory); plan `hours: 13`, `budget: 14`, `projected: 77.3`, strategies `["Mandatory first", "Maximum gain", "Balanced"]`.
- Every activity ID existed in the offline planner's tasks; hours/gain were identical to planner values; offline fallback returned planner order `["sql", "rest-apis"]].

**Markdown-wrapped JSON real contract check:**

Direct Ollama prompt: `"Return one JSON object wrapped in a ```json Markdown code fence ..."`

Actual Ollama `qwen2.5:1.5b` response:

```text
```json
{
  "ok": true,
  "items": [1, 2]
}
```
```

`backend.llm.parse_json_object` returned `{"ok": true, "items": [1, 2]}` (verified). A separate raw requirements prompt wrapped a JSON array in a fence; `parse_json_object` correctly rejected the non-object, demonstrating object-only validation.

### 4.4 Timeout, unavailable provider, and isolation checks

- **Unavailable endpoint** (loopback port 1, connection refused): polish returned `provider: "rules"` in `2.752s`; requirements `mode: "fallback"` in `2.803s`; learning `provider: "rules"` in `2.878s`.
- **Timeout** (local loopback server accepts and never answers): polish returned `provider: "rules"` after `8.817s` (bounded attempt timeout; no crash). Existing pytest also mocks timeout/retry/rate-budget paths.
- **Isolation**: a second synthetic user received HTTP `404` for `GET /api/analyses/{id}`, `GET /api/analyses/{id}/review`, and `POST /api/ai/learning` on the first user's analysis. Unit tests additionally verify owner-separated cache keys, stale revision `409`, edit invalidation, and account deletion cache clearing.

### 4.5 Cold vs warm timings

Cold = after `ollama stop qwen2.5:1.5b` (includes local model load). Warm = subsequent call in the same process/model state. One run on the target laptop using TestClient wall-clock time; timings vary by run.

| Task | Cold (s) | Warm (s) | Provider / outcome |
| --- | ---: | ---: | --- |
| Résumé polish | 4.283 | 1.005 | `llm` / `llm` |
| Summary suggestion | 4.926 | 1.007 | `llm` / `llm` |
| Requirement hints | 6.402 | 2.143 | `hybrid` / `hybrid` |
| Interview feedback | 4.505 | 1.306 | `llm` / `llm` |
| Interview prep reorder | 8.834 | 4.799 | `used:false` / `used:true` |
| Résumé review wording | 4.785 | 0.678 | `llm` / `llm` |
| Learning recommendations | 4.842 | 1.351 (uncached), 0.010 (cache hit) | `llm` / `llm` |
| Unavailable polish/requirements/learning | — | 2.752 / 2.803 / 2.878 | rules fallback |
| Timeout polish | — | 8.817 | rules fallback |
| Offline polish/learning | — | 0.007 / 0.058 | rules |

Before explicit-index prompt fixes, one pre-fix real probe of summary with 9 candidates returned out-of-range `{"edits":[3,17]}` and one cold wording probe selected ineligible index `1`; the backend correctly rejected both and fell back. After adding explicit index descriptors, the measured runs produced valid structured outputs for polish, summary, requirements, feedback, review, and learning, except the cold interview reorder which still fell back safely. This is why fallback/provider display is required in UI.

## 5. Real vs mocked test evidence

### Real local Ollama evidence

- Live verification script (temporary, not committed) with Ollama `qwen2.5:1.5b`, 11 synthetic checks all `true`: local-edit-only polish, aspirational line preserved, summary sources local, requirement spans verbatim/not waived, no hiring outcome, interview questions local, master profile preserved, review diff linked to source, learning IDs from planner, unavailable fallback, timeout fallback.
- Real timings and outputs in sections 4.3–4.5.
- Real Markdown-fence parse check in section 4.3.

### Mocked/CI evidence (pytest)

- `backend/test_phase15a.py` mocks provider replies to test deterministic validation, schema retry, offline fallback, prerequisite rejection, cache hits/isolation/edit/deletion invalidation, and auth.
- Existing `backend/test_audit.py` mocks timeout/fallback and checks private prompt text is absent from logs.
- Existing `backend/test_final_sprint.py` mocks provider budgets (12/session, 60/process), task model routing, cache separation, private-answer non-disclosure to provider, and interview feedback behavior.
- Existing `backend/test_phase9.py` mocks index-only question ordering and verifies no invented questions/facts.
- Existing `backend/test_resume_parsing.py` and `test_career_analysis.py` verify summary/requirements/wording groundedness and source-only edits.

No mocked test was counted as real Ollama verification.

## 6. Regression results (actual commands)

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | `251 passed, 2 skipped, 1 warning, 12 subtests passed in 79.82s` (warning is `.pytest_cache` write/permission warning) |
| `.\.venv\Scripts\python.exe -m backend.acceptance` | `PASS: two students, deduplication, three evidence states, separate scores, decisions, approval, selectable PDF, master preservation, isolation, conflicts, uploads, no required skills and logout.` |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v2` | `PASS: roles, insights, ATS, roadmap, timed tests, jobs, tracker, interview, dashboard, AI fallback and logout.` |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v3` | `PASS: role-fit ranking, ATS groups, review + rewritten PDF, unique unseen questions, coding section and live-jobs switch.` |
| `.\.venv\Scripts\python.exe -m backend.evaluate` | `profiles: 18`, `true_positive: 24`, `false_positive: 0`, `false_negative: 0`, precision/recall/F1 `1.0`, median `0.438 ms`, `structure.cases: 4` correct `4` accuracy `1.0`, `requirements.cases: 4` correct `4` accuracy `1.0`, no mismatches. |
| `.\.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` |
| `py_compile` on changed Python files | exit 0, no output |
| `git diff --check` | exit 0, no output (clean) |

## 7. Frontend integration requirements / remaining work

### Required before exposing new learning recommendations in UI

1. Add a learning-recommendations panel (for example in `PreparationPlan.tsx`) that calls `POST /api/ai/learning` with `{analysis_id, revision}` after a preparation plan is saved/loaded.
2. Display the planner's `hours`, `budget`, `projected` and each `recommendations[]` item (`skill`, `activity_id`, `mandatory`, `hours`, `explanation`), clearly noting that the planner owns hours/completion/readiness and the optional model only ranked the shortlist.
3. Show the `provider` (`llm` vs `rules`) and an offline/fallback indicator; never block the rules-only workflow if the request fails or returns `rules`.
4. Handle `409` stale revision by reloading the analysis/preparation state, `404` for inaccessible analysis, and `422` invalid planner preferences.
5. Do not send résumé text or free-form answers from the client; the endpoint only needs analysis ID and revision.
6. Optionally integrate `POST /api/profile/summary-suggestion` into the profile editor later; it is currently not called by the React UI and must remain approval-based/offline-safe.

Existing UI already calls polish, requirements hints, interview feedback, interview prep, and review endpoints; those contracts were preserved and no frontend files were changed in this task.

### Remaining limitations / gaps

- Job requirement extraction returns validated verbatim spans, not explicit canonical catalogue IDs; the local model can choose broad phrases such as `"customer operations"` or `"backend services"`. These remain review suggestions and must not be auto-accepted. Mapping spans to catalogue IDs offline before applying corrections is still a worthwhile follow-up.
- Interview coaching selects a deterministic local hint tied to the missing answer signal/rubric concept; it is not yet explicitly linked to a persisted reviewed target requirement in every case. The model never writes free-form coaching text or hiring predictions.
- Per-request preview/consent for a hosted/remote provider is not implemented; current live setup is operator-configured loopback Ollama only. Do not enable Gemini or another hosted provider without adding explicit consent/preview, quota handling and data-terms review.
- `qwen2.5:1.5b` is small and occasionally emits invalid/out-of-range/ineligible indices or malformed schema output; the backend rejects and falls back, so UI must not present AI provider usage as guaranteed. Cold interview ordering fell back in the live run.
- Caches and rate budgets are single-process in-memory structures (bounded TTL for learning; process-local); multi-worker deployment would need shared storage or sticky sessions.
- Hosted-provider evaluation, Qwen2.5-7B comparison, memory profiling, and multi-worker concurrency/persistence testing were not performed.
- No commit, push, merge, branch switch, permanent env change, additional model download, paid API call, real student data use, Jobs change, or frontend change was made.

## 8. Next steps

1. Integrate the new learning endpoint into `PreparationPlan.tsx` with provider/fallback messaging and stale-revision handling; optionally add the approval-based summary draft UI.
2. Map validated requirement spans to canonical catalogue IDs offline and keep student review before matching.
3. Explicitly tie coaching hints to reviewed target requirements (role pack/target requirement context) with synthetic relevance tests.
4. If hosted AI experiments are pursued, add a per-request preview/consent step, redaction policy and quota/billing guards before enabling any remote endpoint.
5. Evaluate a larger local model only if target RAM supports it; compare JSON validity, latency and rules agreement on a fixed synthetic benchmark.
6. Add shared cache/budget storage if deploying multiple worker processes.

## 9. Repository state at handover

(Actual outputs are appended below after running the final commands; no commit/push was performed.)

```text
$ git branch --show-current
feature/phase-15-ai

$ git status --short
 M backend/evidence.py
 M backend/interview_prep.py
 M backend/llm.py
 M backend/main.py
 M backend/routes/ai.py
 M backend/routes/interview.py
?? FINAL_CLEAN_RELEASE_REPORT.md
?? OVERNIGHT_PROGRESS.md
?? PHASE_15A_AI_REPORT.md
?? backend/test_phase15a.py
?? css_changes.txt

$ git diff --stat
 backend/evidence.py         |   8 +-
 backend/interview_prep.py   |  11 +-
 backend/llm.py              |  86 +++++++++++++---
 backend/main.py             |   1 +
 backend/routes/ai.py        | 239 ++++++++++++++++++++++++++++++++++++++++++--
 backend/routes/interview.py |   8 +-
 6 files changed, 322 insertions(+), 31 deletions(-)

$ git diff --check
(exit 0, no output)
```

Untracked `backend/test_phase15a.py` and `PHASE_15A_AI_REPORT.md` are new Phase 15A files; `FINAL_CLEAN_RELEASE_REPORT.md`, `OVERNIGHT_PROGRESS.md`, and `css_changes.txt` were pre-existing untracked files and were not modified.

## Phase 15B — Job Discovery & Providers

*Source: `development/PHASE_15B_JOBS_REPORT.md`*

**Branch:** `feature/phase-15-jobs`
**Baseline:** `ac9e7f5`
**Date:** 2026-12-17

---

## 1. Features Implemented

### Real Job Integration
- **Configurable Greenhouse Job Board adapter** (`backend/job_sources.py`): Uses the unauthenticated public Greenhouse Job Board API (`https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`) for employer-approved boards (`JOBS_PROVIDER=greenhouse`, `JOBS_GREENHOUSE_BOARD=<token>`, optional `JOBS_GREENHOUSE_COMPANY`).
- **Preserved aggregators:** Existing Adzuna, JSearch (RapidAPI), and Jooble adapters remain intact and disabled by default.
- **Official employer links & validation:** Every listing's `apply_url` is canonicalized and validated with `opportunities.canonical_url`; malformed or non-HTTP(S) links (such as `javascript:` URIs) are dropped.
- **Source attribution:** Clearly distinguishes `Sample data` (`synthetic`), `Imported by you` (`user-imported`), `Greenhouse (<Company>)` (`provider`, `verified=True`), and aggregator live listings.

### India-Specific Job Discovery
- **Location alias normalization** (`backend/opportunities.py`): Bidirectional normalization and matching for `Bengaluru` / `Bangalore` (as well as `Mumbai`/`Bombay`, `Chennai`/`Madras`, `Kolkata`/`Calcutta`, `Gurugram`/`Gurgaon`, `Delhi`/`New Delhi`/`Delhi NCR`).
- **India-specific remote eligibility:** Evaluates `remote_eligibility` (`india`, `restricted`, `unknown`, `not_applicable`) from location and description evidence, preserving `unknown` when country eligibility is not stated.
- **Stage & experience filtering:** Distinct filtering for `internship`, `graduate`, `fresher`, `entry-level`, and `full-time` roles, plus `remote_scope` filtering and `experience_levels` preference support.

### Intelligent Job Matching
- **Evidence-based scoring & explanation:** Explains match scores via `explanation` (`50% required skills + 20% preferred skills + 20% role readiness + 10% career relevance`) and surfaces `required_alignment`, `preferred_alignment`, `readiness`, `career_relevance`, `matched`, `partial`, `missing_required`, `partial_required`, and `missing_preferred`.
- **Separate eligibility display:** Displays `eligibility` (`meets`, `check`, `fails`, `unknown`) and `remote_eligibility` separately from match percentages without fabricating requirements.
- **Preparation activity recommendations:** Recommends up to 4 targeted preparation activities (`prep_activities`) from `backend/data/resources.json` for missing required, unverified, and missing preferred skills.

### Job Lifecycle
- **Duplicate prevention:** Deduplicates by `(provider, external_id)`, canonical `apply_url`, and normalized `(title, company, normalized_location, employment_type, deadline)` (catching `Bengaluru`/`Bangalore` duplicates).
- **Expiry & withdrawal handling:** Recognizes `expired`, `withdrawn`, and `closed` statuses (including past-deadline listings), suppresses them from default recommendations, and preserves them in `saved_only=true`, `include_closed=true`, and the application tracker.
- **Freshness & error handling:** Surfaces `last_refreshed` timestamp and `stale` flag in `/api/jobs`; handles HTTP 429 (`quota_exhausted`), timeouts (`504`), auth errors (`502`), and malformed payloads (`502`) without wiping cached or saved jobs.
- **Application tracker integration:** Save/unsave, analyze job, and add-to-tracker actions preserve application history; PlacementPilot never auto-submits applications.

### Frontend & User Experience
- Upgraded [src/pages/Jobs.tsx](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/src/pages/Jobs.tsx) with dedicated stylesheet [src/jobs.css](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/src/jobs.css) preserving the Indigo & Teal design system across Light, Dark, and System themes.
- Added freshness status bar, separate eligibility strip, score breakdown grid, preparation activity recommendations, and `remote_scope` / `include_closed` filters.
- Verified responsive layout with zero horizontal overflow at `360px`, `390px`, `768px`, `1280px`, and `1440px`.

---

## 2. Files Created and Modified

- **Created:**
  - `backend/test_phase15b.py` — Dedicated Phase 15B regression suite (6 test functions covering providers, Greenhouse adapter, India normalization, dedupe, errors, expiry, prep, and tracker persistence).
  - `src/jobs.css` — Dedicated responsive, theme-aware Jobs stylesheet.
  - `local_tests/phase15b-screenshots/jobs-light-1280.png` — Light theme desktop screenshot.
  - `local_tests/phase15b-screenshots/jobs-dark-1280.png` — Dark theme desktop screenshot.
  - `local_tests/phase15b-screenshots/jobs-mobile-390.png` — Mobile 390px screenshot.
  - `PHASE_15B_JOBS_REPORT.md` — This report.
- **Modified:**
  - `backend/job_sources.py` — Added Greenhouse adapter, URL canonicalization, HTML unescaping, work mode inference, and structured `JobProviderError` handling.
  - `backend/opportunities.py` — Added India city alias normalization, `remote_eligibility`, `graduate` stage, `expired`/`withdrawn` status handling, `recommended_prep`, and `explanation`.
  - `backend/routes/jobs.py` — Added `live_status` (`last_refreshed`, `stale`), `remote_scope` and `include_closed` filters, alias-aware location filtering, and structured provider error responses.
  - `src/api.ts` — Extended `Job`, `JobMatch`, `JobPreferences`, and `LiveStatus` TypeScript types.
  - `src/pages/Jobs.tsx` — Integrated freshness bar, eligibility strip, score breakdown, preparation activities, and new filters.
  - `.env.example` — Documented `JOBS_PROVIDER=greenhouse`, `JOBS_GREENHOUSE_BOARD`, and `JOBS_GREENHOUSE_COMPANY`.

---

## 3. Provider Configuration Instructions

All live providers are **disabled by default** (`JOBS_PROVIDER` unset). To enable one in `.env`:

- **Greenhouse (no API key or paid subscription required):**
  ```env
  JOBS_PROVIDER=greenhouse
  JOBS_GREENHOUSE_BOARD=<employer-board-token>
  JOBS_GREENHOUSE_COMPANY=<Employer Display Name>
  JOBS_TTL_HOURS=6
  ```
- **Adzuna:** `JOBS_PROVIDER=adzuna`, `JOBS_APP_ID=...`, `JOBS_API_KEY=...`, `JOBS_COUNTRY=in`
- **JSearch (RapidAPI):** `JOBS_PROVIDER=jsearch`, `JOBS_API_KEY=...`, `JOBS_COUNTRY=in`
- **Jooble:** `JOBS_PROVIDER=jooble`, `JOBS_API_KEY=...`

---

## 4. Free vs. Credential-Dependent Functionality

- **100% Free & Offline:** Curated sample dataset, manual job import & requirement parsing, evidence-based matching, eligibility checks, preparation recommendations, save/unsave, and application tracker.
- **Free, Unauthenticated Network (Employer-Approved):** Greenhouse Job Board adapter (requires only an employer-approved board token, no API key or subscription).
- **Credential-Dependent:** Adzuna, JSearch, and Jooble require operator-supplied API credentials and compliance with each provider's terms and quotas.

---

## 5. Real vs. Mocked Testing Results

- **Live provider requests:** None executed (per Phase 15B restriction: no live provider requests until approved).
- **Mocked provider tests (`backend/test_phase15b.py`):** All 6 tests passed using synthetic fixtures and mocked `httpx.get` responses, covering default-disabled state, Greenhouse parsing & attribution, malformed link rejection, `Bengaluru`/`Bangalore` normalization & deduplication, India remote eligibility, HTTP 429 quota exhaustion, `ReadTimeout` (504), invalid JSON (502), cache preservation on failure, expiry suppression, preparation recommendations, and tracker persistence.

---

## 6. Regression Results

| Gate | Result |
| --- | --- |
| `npm.cmd run build` | Passed (`tsc --noEmit` + Vite, 2,253 modules transformed) |
| `pytest -p no:cacheprovider -q -rs` | `251 passed, 2 skipped, 12 subtests passed in 21.16s` (2 skips are optional private-PDF tests) |
| `python -m backend.acceptance` | Passed |
| `python -m backend.acceptance_v2` | Passed |
| `python -m backend.acceptance_v3` | Passed |
| `python -m backend.evaluate` | Passed (Precision 1.0, Recall 1.0, F1 1.0 on 18 profiles; Structure 4/4; Requirements 4/4) |
| `python -m pip check` | Passed (`No broken requirements found.`) |
| `python -m backend.browser_smoke` | Passed (128 HTTP 200s, 1 expected anonymous 401, 0 transport failures, 0 page exceptions; Light & Dark contrast checks passed) |
| `git diff --check` | Passed (exit code 0) |

---

## 7. Screenshots

Captured via headless Chromium against the compiled production bundle:
- `local_tests/phase15b-screenshots/jobs-light-1280.png` (Light theme, 1280×900)
- `local_tests/phase15b-screenshots/jobs-dark-1280.png` (Dark theme, 1280×900)
- `local_tests/phase15b-screenshots/jobs-mobile-390.png` (Light theme, 390×844)
- Responsive overflow check (`scrollWidth <= innerWidth`) verified at `360px`, `390px`, `768px`, `1280px`, and `1440px`.

---

## 8. Known Limitations & Remaining Integration Requirements

- Live Greenhouse, Adzuna, JSearch, and Jooble endpoints were tested with mocked HTTP responses only; live network verification requires explicit operator approval and an employer-approved Greenhouse board token or provider key.
- Automatic closure detection for jobs removed from an external feed without an explicit `status` or past `deadline` is intentionally conservative (failed or partial refreshes never mark cached jobs closed).

---

## 9. Git Verification Outputs

```text
$ git branch --show-current
feature/phase-15-jobs

$ git status --short
 M .env.example
 M backend/job_sources.py
 M backend/opportunities.py
 M backend/routes/jobs.py
 M src/api.ts
 M src/pages/Jobs.tsx
?? backend/test_phase15b.py
?? src/jobs.css

$ git diff --stat
 .env.example             |   8 +-
 backend/job_sources.py   | 299 ++++++++++++++++++++++++++++++++++++++---------
 backend/opportunities.py | 219 ++++++++++++++++++++++++++++++----
 backend/routes/jobs.py   |  42 +++++--
 src/api.ts               |  23 +++-
 src/pages/Jobs.tsx       | 170 +++++++++++++++++++++------
 6 files changed, 639 insertions(+), 122 deletions(-)

$ git diff --check
(exited with code 0; no whitespace errors)
```

## Phase 15B1 — Job Discovery Refinement

*Source: `development/PHASE_15B1_REFINEMENT_REPORT.md`*

**Branch:** `feature/phase-15-jobs`
**Baseline:** `ac9e7f5`
**Date:** 2026-12-17

---

## 1. Refinements Implemented

### Job Discovery Layout
- **Reduced vertical space above job listings:** Consolidated the separate freshness banner and header tag into a single compact `.jobs-head-meta` strip in `.page-head`, and moved `More filters`, `Preferences`, and `Add opportunity` into a single compact `.jobs-toolbar-actions` bar inside the search panel.
- **Jobs as primary focus:** On desktop (`1280×900`), the first row of matched job cards (titles, match rings, tags, eligibility, descriptions, and proven/missing skills) is now immediately visible in the initial viewport.
- **Compact expandable panels:** `More filters`, `Preferences`, and `Add opportunity` (manual job import) expand inline inside `.jobs-controls` only when toggled, preserving keyboard accessibility (`aria-expanded`) and existing test selectors.

### Mobile Experience
- **Full-width search & stacked filters:** At `<= 640px`, `.jobs-filters-row` stacks into a single column with `width: 100%` inputs/selects and `42px` minimum touch targets.
- **Mobile card actions:** `.job-actions` switches to a 2-column grid with the primary `Apply on official site` / `Company careers` CTA spanning full width.
- **Overflow prevention:** Applied `min-width: 0` and `overflow-wrap: anywhere` to `.jobs-card .job-head` titles and company/location lines. Verified zero horizontal overflow (`scrollWidth <= innerWidth`) at `360px`, `390px`, `768px`, `1280px`, and `1440px`.

### Shared-Header Integration Note (Reported Without Modifying Shared Files)
- In mobile viewports (`390px`), the shared `.topbar` in `src/style.css` / `src/components.tsx` wraps the `+` (`New target`) primary button onto a second row below the theme switcher and `Quick test` icon button when the role eyebrow (`SOFTWARE ENGINEER`) wraps to two lines.
- **Recommended shared-header follow-up (for main integration):** Set `white-space: nowrap` / `text-overflow: ellipsis` on `.topbar .eyebrow` and allow `.topbar-actions` to keep the theme toggle, `Quick test`, and `+` button on a single compact row at `360px`–`390px`.

### Student-Friendly Language
- Replaced internal `"Phase 4 parser"` reference with `"PlacementPilot extracts required and preferred skills locally without contacting the source URL."`
- Replaced technical duplicate message (`"duplicate opportunity record(s) hidden by provider id, canonical URL or exact title/company/location/type"`) with concise student-friendly copy: `"{N} duplicate job(s) hidden"`.
- Clarified source tags (`Sample`, `Imported`, `Greenhouse (<Company>)`) and unknown salary (`Salary not disclosed`).

### Duplicate Prevention Fix (Requisition IDs)
- **Defect found & fixed in [backend/opportunities.py](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/backend/opportunities.py):** Previously, `dedupe()` merged two listings with the same `(title, company, location, employment_type, deadline)` even when they came from a live provider with **different valid requisition IDs** (`external_id`).
- **Fix:** `dedupe()` now retains distinct live-provider requisitions (`provider not in ("", "fixture", "manual")` with distinct `external_id` and distinct canonical `apply_url`), while still merging repeated `(provider, external_id)`, matching canonical `apply_url`, and `Bengaluru`/`Bangalore` duplicates without distinct live requisition IDs.
- **Regression test added:** `test_dedupe_preserves_distinct_requisitions_and_merges_duplicates` in [backend/test_phase15b.py](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/backend/test_phase15b.py).

---

## 2. Visual Evidence (`local_tests/phase15b1-screenshots/`)

All 14 screenshots were captured via headless Chromium against the compiled production bundle:
- `desktop-light-initial.png` — Desktop Light initial viewport (`1280×900`)
- `desktop-dark-initial.png` — Desktop Dark initial viewport (`1280×900`)
- `desktop-light-full.png` — Full-page Light capture from scroll position 0
- `desktop-dark-full.png` — Full-page Dark capture from scroll position 0
- `desktop-light-cards.png` — Desktop Light complete job cards
- `desktop-dark-cards.png` — Desktop Dark complete job cards
- `mobile-light-cards.png` — Mobile Light complete job cards (`390×844`)
- `mobile-dark-cards.png` — Mobile Dark complete job cards (`390×844`)
- `state-expanded-explanation.png` — Expanded eligibility, score breakdown & preparation activities
- `state-advanced-filters.png` — Expanded advanced filters
- `state-manual-import.png` — Expanded manual job import form
- `state-saved-jobs.png` — Saved jobs view
- `state-empty-results.png` — Empty results state with Clear filters action
- `state-provider-failure.png` — Mocked HTTP 429 provider failure preserving curated listings

---

## 3. Verification Results

| Gate | Result |
| --- | --- |
| `npm.cmd run build` | Passed (`tsc --noEmit` + Vite, 2,253 modules transformed) |
| `pytest -p no:cacheprovider -q -rs` | `252 passed, 2 skipped, 12 subtests passed in 329.21s` (2 skips are optional private-PDF tests) |
| `python -m backend.acceptance` | Passed |
| `python -m backend.acceptance_v2` | Passed |
| `python -m backend.acceptance_v3` | Passed |
| `python -m backend.evaluate` | Passed (Precision 1.0, Recall 1.0, F1 1.0 on 18 profiles; Structure 4/4; Requirements 4/4) |
| `python -m pip check` | Passed (`No broken requirements found.`) |
| `python -m backend.browser_smoke` | Passed (128 HTTP 200s, 1 expected anonymous 401, 0 transport failures, 0 page exceptions; Light & Dark contrast checks passed) |
| `git diff --check` | Passed (exit code 0) |

---

## 4. Git State

```text
$ git branch --show-current
feature/phase-15-jobs

$ git status --short
 M .env.example
 M backend/job_sources.py
 M backend/opportunities.py
 M backend/routes/jobs.py
 M src/api.ts
 M src/pages/Jobs.tsx
?? PHASE_15B_JOBS_REPORT.md
?? backend/test_phase15b.py
?? src/jobs.css
(plus PHASE_15B1_REFINEMENT_REPORT.md)

$ git diff --stat
 .env.example             |   8 +-
 backend/job_sources.py   | 299 +++++++++++++++++++++++++------
 backend/opportunities.py | 239 ++++++++++++++++++++++---
 backend/routes/jobs.py   |  42 ++++-
 src/api.ts               |  23 ++-
 src/pages/Jobs.tsx       | 456 ++++++++++++++++++++++++++++++-----------------
 6 files changed, 812 insertions(+), 255 deletions(-)
```

## Phase 15D1 — AI Integration Verification

*Source: `development/PHASE_15D1_AI_INTEGRATION_REPORT.md`*

Date: 2026-12-17\
Branch: `feature/phase-15-ai`\
Working tree: uncommitted; no commit, push, merge or branch switch was performed during this work.\
Data used: synthetic fixtures only (no real student data).\
Real provider used for live verification: local Ollama `qwen2.5:1.5b` at `http://127.0.0.1:11434/v1` (loopback only, no API key, no cloud/paid AI, no model download during this work).

## 1. Summary

Integrated the optional local AI backend from Phase 15A into the React frontend with an offline-first, approval-based workflow:

- `GET /api/ai/status` drives a cached availability badge in the sidebar and AI panels, and distinguishes `AI-assisted` results from deterministic planner/rules results.
- `POST /api/profile/summary-suggestion` is available as an optional résumé-editor assistant that compares the current summary with a suggested summary, shows supporting source lines, allows editing/rejecting/approving into the local draft, and never saves the master résumé by itself.
- `POST /api/ai/learning` is integrated into the preparation plan with `analysis_id` + `revision`, AI/rules source labeling, planner-owned hours/completion/readiness, stale-response protection, and explicit `409`/`404`/`422`/`503` handling.
- Requirement hints now map validated spans to canonical catalogue skills and canonical IDs where possible; unmatched general phrases are preserved in a manual-review `uncertain` list instead of being shown as technical skills. Waived clauses are never promoted.
- Interview feedback accepts an optional reviewed `analysis_id`, verifies ownership, and uses reviewed target requirements for relevance and missing-answer-element coaching without changing deterministic scoring.
- Light/Dark/System themes, mobile layout, loading/retry/error/fallback states, keyboard-accessible controls and same-origin privacy behavior were verified.

All automated checks passed; one initial transient `browser_smoke` CSS-transition assertion passed on immediate rerun (and on a second rerun) with the same bundle and no code change.

## 2. Files created / modified

### Created

- `src/ai.tsx` — dedicated optional-AI client (kept separate from `src/api.ts`); cached `ai/status`, `useAIStatus`, `AIStatusBadge`, status/error message mapping, summary/requirement/polish/learning request helpers, and the approval-based `SummaryAssistant`.
- `local_tests/phase15d1_api_check.py` — synthetic API verification for real Ollama, AI disabled, unavailable provider, malformed provider responses, timeout, and cross-user isolation; writes `local_tests/phase15d1-api-results.json`.
- `local_tests/phase15d1_ui_check.py` — Playwright browser verification using the compiled frontend and live backend with synthetic profile/analysis; writes `local_tests/phase15d1-ui-results.json` and screenshots to `local_tests/phase15d1-screenshots/`.
- `local_tests/phase15d1-uncertain-probe.json` — direct real-Ollama requirement-review probe preserving general phrases as `uncertain`.
- `PHASE_15D1_AI_INTEGRATION_REPORT.md` — this report.

### Modified in the frontend

- `src/main.tsx` — global sidebar `AIStatusBadge`; passes `analysisId` to the Interview page.
- `src/pages/Prepare.tsx` — `SummaryAssistant` in step 2; `ReviewClauses` requirement-hints UI in step 4 with canonical catalogue badge, quote, explicit Add buttons, and manual-review `Needs your judgement` section.
- `src/pages/PreparationPlan.tsx` — learning recommendations panel using `analysis_id`/`revision`, planner-authority text, source label, activity/skill/priority/hours/explanation/prerequisites display, stale-response sequence guard, and `409`/`404`/`422`/`503` messages.
- `src/pages/Interview.tsx` — sends optional `analysisId` with answer feedback and displays reviewed target requirements used for relevance.
- `src/pages/Analysis.tsx` — uses the dedicated AI client and status badge for wording polish.
- `src/style.css` — theme-token styles for AI status, panels, summary comparison, source lists, learning list, and 640px mobile collapse.

### Modified in the backend

- `backend/routes/ai.py` — requirement hints resolve validated verbatim spans through the catalogue (`scan`, canonical name and catalogue skill ID); unmatched phrases go to `uncertain`; waived clauses are ignored; learning items include `priority`; offline/fallback responses include `uncertain: []`.
- `backend/routes/interview.py` — optional `analysis_id` on feedback, owner-checked reviewed target skill extraction (`404` for unknown/foreign analysis), relevance linkage of missing answer elements to reviewed target requirements, generic-question target relevance fallback; deterministic rubric/scoring unchanged.
- `backend/test_phase15a.py` — extended to 10 focused Phase 15D.1 tests covering canonical mapping, general-phrase exclusion/`uncertain`, waived clauses, learning `422`, interview target linkage, generic-question relevance, and cross-user feedback `404`.
- `backend/test_career_analysis.py`, `backend/test_phase4.py` — updated requirement-hint expectations for the canonical/uncertain contract.

### Carried-over Phase 15A working-tree changes (preserved, not reverted)

The working tree still contains the pre-existing uncommitted Phase 15A implementation in:

- `backend/evidence.py`, `backend/interview_prep.py`, `backend/llm.py`, `backend/main.py`
- and the Phase 15A portions of `backend/routes/ai.py`, `backend/routes/interview.py`, `backend/test_phase15a.py`.

No Jobs implementation files, Jobs CSS, `src/api.ts`, `job_sources.py`, or `opportunities.py` were changed.

### Preserved unrelated untracked files

- `FINAL_CLEAN_RELEASE_REPORT.md`
- `OVERNIGHT_PROGRESS.md`
- `css_changes.txt`

These remain untouched and uncommitted.

## 3. Integration details

### 3.1 Availability/status

- `src/ai.tsx` caches the `GET /api/ai/status` promise for the session, with explicit invalidation/retry (`useAIStatus().reload`). Panels share the cached status instead of repeatedly requesting availability.
- `AIStatusBadge` displays `AI ready · qwen2.5:1.5b` when enabled and `Rules-only mode` / `Rules only` when disabled, using theme tokens and a `role="status"` label.
- If the optional provider is unavailable, deterministic features continue; UI panels distinguish `AI-assisted ranking`/`LLM` results from `Deterministic planner order`/`rules` and show an `AI suggestions unavailable` fallback note where applicable.

### 3.2 Résumé summary suggestion

- `SummaryAssistant` is inside a collapsed `<details>` in the résumé editor.
- It shows:
  - `Current summary` (or `No summary yet.`),
  - editable `Suggested summary` textarea,
  - `Supporting source lines` with section pills,
  - `Use suggestion in draft` and `Reject`.
- Applying only calls the caller's local draft update. The master profile is unchanged until the user explicitly saves the résumé. Reject clears the suggestion without altering the draft.
- A stale request guard discards a suggestion if the résumé draft changes or the panel unmounts while loading.
- When local AI is off, the button is disabled and a message instructs the user to write their own summary; manual editing remains fully usable. Provider `503`/timeout/error displays a retryable error without blocking the editor.

### 3.3 Learning recommendations

- `PreparationPlan` calls `POST /api/ai/learning` with the current `analysis_id` and `revision` after the planner has produced a strategy.
- The panel states clearly that the planner chooses activities and owns hours, prerequisites, completion and readiness; the local model may only rank the existing shortlist by index.
- Each recommendation displays skill, Mandatory/Optional pill, hours, priority, explanation, and prerequisites if any; the header displays provider source, used/budget hours, and hypothetical readiness.
- `409` (stale reviewed target), `404` (analysis inaccessible/removed), `422` (invalid saved preferences) and `503`/other failures are handled with explicit messages and leave the deterministic planner output intact.
- A monotonically increasing request sequence prevents an older learning response from replacing a newer plan/request.

### 3.4 Requirement hints review

- Backend `POST /api/ai/requirements` still sends clauses to the model for candidate spans, but only verified verbatim spans that resolve to catalogue skills become addable suggestions. Each suggestion includes `skill`, `canonical`, and `canonical_id` (e.g. `Docker` / `docker`, `Python` / `python`).
- General phrases such as `customer operations`, `NimbusWidget`, `backend services`, or `good communication` are not returned as skills. When the model returns a non-catalogue phrase it is preserved as `{clause, span, reason}` in `uncertain` for manual review.
- Clauses matching waiver wording are skipped; waived requirements are never auto-promoted.
- The UI shows matched suggestions with canonical catalogue pill, original quotation, and explicit `Add as required` / `Add as preferred` buttons; nothing is added to target fields until the user clicks. Unmatched phrases appear under `Needs your judgement` with no Add buttons.
- Offline mode returns `mode: offline` with empty lists; provider failure returns `mode: fallback`; manual target editing remains available.

### 3.5 Interview feedback relevance

- `DrillAnswer` accepts optional `analysis_id`; `reviewed_target_skills` reads reviewed required/preferred skills only after `owned_analysis` ownership verification. A foreign or unknown analysis returns `404`.
- Feedback response includes `target: { skills: [...], reviewed: true|false }`; the UI displays `Reviewed target requirements used for relevance · ...` when present.
- Missing answer elements are linked to reviewed target requirements in coaching suggestions (e.g. `Your answer is missing Action, Outcome. Connect it to reviewed target requirements such as SQL.`). For generic questions without a rubric-specific skill, the top reviewed target requirements provide role relevance.
- Deterministic signal/rubric scoring is unchanged; the answer/hints never claim an achievement or outcome the student did not state.

### 3.6 Accessibility, themes and privacy

- All new controls use semantic buttons/textareas/status/alert roles and remain keyboard-operable.
- Status/availability/error text uses `role="status"`/`role="alert"` and selected buttons disable while busy.
- Light and Dark themes use existing CSS variables; System preference resolves through the existing theme hook and was exercised in the UI test.
- Mobile 390px viewport was checked for horizontal overflow in the summary and learning screens, and the summary comparison collapses to one column.
- Client requests are same-origin `/api/...` calls; provider credentials stay server-side. Requirement inputs are contact-scrubbed server-side; learning sends only analysis/revision IDs; summary uses only local résumé lines; no cloud/paid provider was configured.

## 4. Real local Ollama verification

Environment used in test processes only (no permanent env changes):

```text
LLM_BASE_URL=http://127.0.0.1:11434/v1
LLM_MODEL=qwen2.5:1.5b
Ollama installed and warm with qwen2.5:1.5b; no model download performed.
```

### 4.1 API verification (`local_tests/phase15d1_api_check.py`)

`local_tests/phase15d1-api-results.json` was written and the script printed `PASS`. Key results:

| Stage / endpoint | Observed result |
| --- | --- |
| Real Ollama `GET /api/ai/status` | `200`, `{"enabled": true, "provider": "llm", "model": "qwen2.5:1.5b"}`, `43.4 ms` |
| Real Ollama `POST /api/profile/summary-suggestion` | `200`, `provider: "llm"`, `requires_approval: true`, text `"Portfolio Management Platform Stack: Java, React, Spring Boot, PostgreSQL"`, sources `[["projects","Portfolio Management Platform"], ["projects","Stack: Java, React, Spring Boot, PostgreSQL"]]`, `1403.1 ms` |
| Real Ollama `POST /api/ai/requirements` | `200`, `mode: "hybrid"`, suggestion `Python` with `canonical: "Python"`, `canonical_id: "python"`, `uncertain: []`, `2007.8 ms` |
| Real Ollama `POST /api/ai/learning` | `200`, `provider: "llm"`, budget `20`, 5 planner activities returned (`Java`, `SQL`, `Git`, `Data Structures`, `OOP`) with planner hours/gain plus priority and explanations, `1388.0 ms` |
| Real Ollama `POST /api/interview/feedback` | `200`, `provider: "llm"`, `target: {reviewed: true, skills: [12 reviewed skills]}`, signals `["Context"]`, hint linking missing `Action, Outcome` to reviewed target requirements such as `SQL`, `1691.4 ms` |
| Real Ollama `POST /api/ai/polish` | `200`, `provider: "llm"`, one changed suggestion, `1575.5 ms`; master résumé unchanged (`true`) |
| AI disabled (env cleared) | status `200` `enabled:false, provider:rules`; summary `503` (`AI summary is not configured...`); requirements `200` `mode:offline`; learning `200` `provider:rules, enabled:false`; feedback `200` `provider:rules` |
| Provider unavailable (closed loopback port) | summary `503` `2728.4 ms`; requirements `200` `mode:fallback` `3414.8 ms`; learning `200` `provider:rules` `2812.3 ms`; feedback `200` `provider:rules` `2660.3 ms` |
| Malformed provider response (local fixture) | summary `503` `840.5 ms`; requirements `mode:fallback`; learning `provider:rules`; feedback `provider:rules` |
| Provider timeout (local fixture sleeps past 8s attempt timeout) | requirements `mode:fallback` in `8475.0 ms`; learning `provider:rules` in `8600.0 ms` |
| Cross-user isolation (second user, AI disabled) | learning `404`, feedback `404`; requirements `200` `mode:offline`; summary `503`; second user's master profile remains empty; no provider-bound data or analysis leaked |

Real-Ollama uncertain-phrase probe (`local_tests/phase15d1-uncertain-probe.json`) submitted general/waived clauses including `"Work across customer operations using NimbusWidget."`, `"Deploy services with Kubernetes or Docker."`, `"Docker is not required."` and `"Good communication is expected."`. Observed:

```json
{
  "mode": "hybrid",
  "suggestions": [],
  "uncertain": [
    {
      "clause": "Work across customer operations using NimbusWidget.",
      "span": "NimbusWidget",
      "reason": "No catalogue skill matched this phrase. Decide manually."
    }
  ]
}
```

An earlier real probe returned `"customer operations"` in `uncertain` instead of `"NimbusWidget"`, demonstrating natural small-model variation while never promoting the phrase to a skill or promoting the waived Docker clause.

### 4.2 Browser verification (`local_tests/phase15d1_ui_check.py`)

The Playwright journey used the compiled frontend (`dist/assets/index-DTRks_IX.js` / `index-Ch43Cje3.css`) against a live FastAPI server with a temporary SQLite database and synthetic profile/analysis. It printed `PASS` and wrote `local_tests/phase15d1-ui-results.json`. Checks observed:

- **Summary suggestion**: real provider result visible, suggested text `111` characters, `2` supporting source lines, current summary shows `No summary yet.`, reject clears suggestion, edit + apply updates only the draft, master profile equals pre-test profile (not saved automatically).
- **Learning recommendations**: `provider: "llm"`, label `AI-assisted ranking`, 5 recommendations displayed with skill/priority/hours/explanation, planner-authority text present; mocked `409` route showed stale-target message and no recommendations; real load after unroute succeeded.
- **Requirement hints**: real local Ollama run returned `mode: "hybrid"` with canonical `Docker` (`canonical_id: "docker"`); no general phrase became a suggestion; Add as preferred did not auto-add before click, then added `Docker` to the Preferred field and disabled its button.
- **Interview feedback**: `provider: "llm"`, reviewed target skills shown, missing `Action, Outcome` hint linked to reviewed target requirements, deterministic signal set remained only `["Context"]` (no fabricated action/outcome).
- **Rules-only inspection**: after reload with LLM env removed, sidebar showed `Rules only`, summary button disabled with manual-writing guidance, learning button disabled with planner-stays-available note; manual summary input remained editable and deterministic preparation strategy remained visible.
- **Themes/mobile**: Light, Dark and System switched via the existing theme controls; System resolved to a light/dark value; 390px viewport checks had no horizontal overflow.
- **Console/network**: `page_errors: []`, `failed_requests: []`, API statuses `{200: 31, 409: 1, 401: 1}` and expected console entries only for the initial unauthenticated `401` and the intentional mocked `409`; no unexpected console errors.

### 4.3 Screenshots (`local_tests/phase15d1-screenshots/`)

| File | What it shows |
| --- | --- |
| `01-summary-suggestion-desktop-light.png` | Desktop Light résumé editor with current vs suggested summary, editable suggestion, sources, Apply/Reject. |
| `02-summary-suggestion-desktop-dark.png` | Same summary panel in Dark theme. |
| `03-summary-suggestion-mobile-light.png` | 390px mobile summary panel collapsed to one column, controls visible. |
| `04-learning-recommendations-desktop-light.png` | Desktop learning panel with `AI-assisted ranking`, budget/readiness, priorities, hours, explanations, planner-authority text. |
| `05-learning-recommendations-mobile-light.png` | 390px mobile learning panel without overflow. |
| `06-requirement-hints-desktop-light.png` | Requirement review with canonical `Docker` suggestion (`catalogue: docker`), source quotation, explicit Add buttons. |
| `07-interview-coaching-desktop-light.png` | Interview feedback showing AI coaching priority, reviewed target requirements, and linked missing-element hint. |
| `08-rules-only-resume-desktop-light.png` | Rules-only résumé editor with disabled summary generation and manual-writing guidance. |
| `09-rules-only-planner-desktop-light.png` | Rules-only preparation plan showing deterministic planner order remains available while optional AI is disabled. |

## 5. Real vs mocked/local-fixture evidence

### Real local Ollama (`qwen2.5:1.5b`)

- API real-Ollama stage in `phase15d1-api-results.json`: status, summary suggestion, requirement hints, learning recommendations, interview feedback, answer polish and master-preservation check.
- Direct requirement-review uncertain probe in `phase15d1-uncertain-probe.json`.
- Browser journey `phase15d1_ui_check.py` used real Ollama for summary suggestion, learning recommendations, requirement hints, interview feedback and theme/rules-only transitions; screenshots reflect real model runs, with the 409 conflict route intentionally mocked for deterministic error-state testing.

### Mocked / unit / local-fixture evidence

- `backend/test_phase15a.py` (and existing suites) mock provider responses to test schema/fence validation, fallback paths, canonical/uncertain/waived requirement behavior, learning `422`, cache isolation and ownership, retry/budget limits, timeout handling and deterministic scoring.
- API script stages for unavailable provider, malformed responses, timeout and cross-user isolation used local fake/closed loopback servers, not Ollama; these are labeled as local fixture tests and are not counted as real model evidence.
- Forced empty requirement suggestions on some real small-model runs exercised the safe fallback path; canonical mapping itself was verified through real successful runs and mocked deterministic unit tests.

## 6. Automated verification results

| Command | Actual result |
| --- | --- |
| `npm run build` (`tsc --noEmit && vite build`) | Passed; `2253 modules transformed`; output `dist/assets/index-DTRks_IX.js` (`383.85 kB`) and `dist/assets/index-Ch43Cje3.css` (`35.06 kB`). |
| `.\.venv\Scripts\python.exe -m pytest -q` | `255 passed, 2 skipped, 1 warning, 12 subtests passed in 94.02s` (warning is pytest cache permission warning; no test failures). |
| `.\.venv\Scripts\python.exe -m backend.acceptance` | `PASS: two students, deduplication, three evidence states, separate scores, decisions, approval, selectable PDF, master preservation, isolation, conflicts, uploads, no required skills and logout.` |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v2` | `PASS: roles, insights, ATS, roadmap, timed tests, jobs, tracker, interview, dashboard, AI fallback and logout.` |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v3` | `PASS: role-fit ranking, ATS groups, review + rewritten PDF, unique unseen questions, coding section and live-jobs switch.` |
| `.\.venv\Scripts\python.exe -m backend.evaluate` | `profiles: 18`, `true_positive: 24`, `false_positive: 0`, `false_negative: 0`, precision/recall/F1 `1.0`, `median_ms: 2.288`, structure `4/4` correct (`accuracy 1.0`), requirements `4/4` correct (`accuracy 1.0`), no mismatches. |
| `.\.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` |
| `.\.venv\Scripts\python.exe -m backend.browser_smoke` | `PASS: compiled Analysis, readiness projection, cross-role comparison, project evidence, interview feedback mobile navigation, JD review, target revisions and profile refresh.` (final rerun; `API response codes {200: 132, 401: 1}`, 0 page exceptions, 0 transport failures). |
| `.\.venv\Scripts\python.exe local_tests\phase15d1_api_check.py` | `PASS`, results written to `local_tests\phase15d1-api-results.json`. |
| `.\.venv\Scripts\python.exe local_tests\phase15d1_ui_check.py` | `PASS`, 9 screenshots and `local_tests\phase15d1-ui-results.json` written. |
| `git diff --check` | Exit 0, clean (only Git CRLF conversion warnings for `src/main.tsx`, `src/pages/Prepare.tsx`, `src/style.css`). |

Browser smoke note: one earlier run in this session hit a transient `AssertionError` in `backend/browser_css.py:check_active_test` (`selected` vs `unselected` background-color comparison during theme switching). Two immediate reruns with the same compiled bundle passed, including all theme/contrast and navigation checks; no application or test code was changed for that assertion. This is recorded here for transparency.

## 7. Remaining limitations / notes

- `qwen2.5:1.5b` is a very small local model and its structured choices vary between runs. It can omit some valid spans, return only a subset of hints (for example Docker without Kubernetes), or produce broad phrases; the backend validates every result and safely falls back or routes phrases to manual `uncertain` review. It never auto-adds target skills or invents résumé facts.
- Résumé summary generation requires an enabled provider; with rules-only mode the button is intentionally disabled and the user edits the summary manually. Provider failure/503 leaves the editor usable.
- Requests are bounded by the existing Phase 15A limits (8s per attempt, 20s budget, 12 calls/session); timeout/fallback paths are intentionally slower than deterministic planner operations. No background polling or automatic AI calls were added.
- The actual summary suggestion can be terse/awkward because it is composed from short résumé lines; it is explicitly editable and requires approval before draft use.
- Provider configuration remains process-specific (`LLM_BASE_URL`, `LLM_MODEL`); no permanent environment change or committed configuration was made. Ollama must be running and the env configured server-side to enable AI.
- The working tree remains uncommitted on `feature/phase-15-ai`; prior untracked report/progress/CSS files are preserved as requested.

## Phase 15D2 — Integration & Regression Verification

*Source: `development/PHASE_15D2_INTEGRATION_REPORT.md`*

**Recommendation.** The combined application is ready for local student-journey testing with rules, optional Ollama, and sample or imported opportunities. Production use of live job feeds still requires operator-authorized verification. All results below come from the integration worktree on 17 December 2026.

## Preservation and integration

| Original worktree | Branch | Initial inventory against ac9e7f5 | Local checkpoint |
|---|---|---|---|
| C:\Users\HP\Desktop\Placement Pilot | feature/phase-15-ai | 14 modified and 7 untracked. Four untracked Phase 15 files entered the checkpoint. | 061dd13 |
| C:\Users\HP\Desktop\PlacementPilot-Jobs | feature/phase-15-jobs | 6 modified and 4 untracked Phase 15 files. | ccc5456 |

The common ancestor was `ac9e7f5fd0fd3e671e37e1702c71fd87cd39ef4b`. The three unrelated AI workspace files (`FINAL_CLEAN_RELEASE_REPORT.md`, `OVERNIGHT_PROGRESS.md`, and `css_changes.txt`) remain untracked. The Jobs worktree is clean. Both feature branches retain their local checkpoint. Git required a per-command safe-directory setting for read access from the sandbox account.

`integration/phase-15` lives at `C:\Users\HP\Desktop\Placement Pilot\local_tests\phase15-integration`, under the original workspace's ignored local_tests directory. Integration merge `123fe51` combined both feature histories without conflicts. The verified application and regression changes are at `a2b77f5`. Main and the Phase 14 backup still point to `ac9e7f5`, and the Phase 13 backup points to `fad397a`. All Git operations were local.

Explicit staging included source, synthetic regressions, example settings, the launcher and reports. The staged and baseline diffs passed Git whitespace checks. Two AI reports use Markdown backslash line breaks in place of trailing spaces. The checkout has ignored directory junctions to the installed Python and Node dependencies in the original workspace. Screenshots, database files, environments, dependency trees, and compiled output are outside the commits.

## Independent review and corrections

| Finding | Integrated behavior and evidence |
|---|---|
| The AI badge treated configuration as readiness and cached it indefinitely. | Local status checks the configured model in the loopback provider's model inventory. An unavailable endpoint or missing model reports unavailable. Explicit remote configuration is labelled configured. Mounted panels share an in-flight check and refresh on window focus. The real backend and browser tests separately exercised inference. |
| Loopback inference could inherit an unrelated OpenAI key or proxy. | Local requests use the endpoint-specific key, if supplied, and bypass environment proxies. Redirect following is disabled. Synthetic request tests verify the availability call carries no ambient cloud credential. Provider fallback logs describe task/failure class and elapsed time. |
| A completed summary suggestion could survive a source edit. | Changing source sections clears the suggestion and invalidates outstanding responses. Summary and wording output come from indexed local candidates. A provider cannot supply arbitrary employers, dates, numbers or prose to insert into a résumé. A student may edit the draft manually. Rejection and draft approval both preserved the saved master in Chrome. |
| All mentioned technologies could become required on a live vacancy. HTML cleanup also erased paragraph boundaries. | The existing requirements parser processes the listing description, including older cached listings without structured requirements. Paragraph boundaries survive cleanup. A Greenhouse regression separates required Python, preferred SQL, and waived Docker. |
| Canonicalization stripped requisition queries, fragments and the www subdomain. | The link retains those destination details and removes UTM parameters. Distinct query-identified vacancies survive deduplication. Explicit provider closure and deadline fields now flow into lifecycle handling. Legacy aggregator payloads were exercised with mocked HTTP. |
| The words “remote in” or an incidental mention of India could count as India eligibility. | The matcher uses location or positive eligibility wording and checks stated restrictions. A “Remote in Europe” fixture remains unconfirmed for India. |
| Import duplicate selection could return an unrelated existing duplicate. | The import path identifies the duplicate record for the new candidate and returns its retained predecessor. Saved jobs and application events remain owner-scoped. |
| Mobile header actions wrapped and their icon-only controls lost accessible names. | The actions stay on one row, the role label truncates when needed, and both controls retain accessible names. Browser checks compare their vertical bounds with the theme switcher at five widths. |
| Reduced motion used a nonzero transition duration, allowing intermediate colors at assertion time. | Reduced-motion styles now disable transitions. Existing contrast and computed-style assertions remain intact. Two integrated browser journeys passed, including the final rebuilt bundle. The historical intermittent failure did not independently reproduce during these runs. |

The two edited historical tests now check the extra uncertain-output field and require both an unknown phrase to stay pending and a known alias to resolve to its canonical skill. The changes retain rejection of ungrounded provider output. The feature and integration regressions, including the optional real-Ollama harnesses, are tracked.

## AI, Jobs and the combined journey

- **AI.** Real `qwen2.5:1.5b` at `http://127.0.0.1:11434/v1` selected source lines for a summary, selected a grounded wording edit, returned quoted skill hints, ranked an existing planner shortlist and selected interview coaching. The model was already installed. The browser rejected a suggestion, edited and approved another into the draft, and compared the saved master before and after. Unsupported phrases require manual review. Waivers, prerequisite order, invalid permutations and stale revisions have explicit regressions.
- **Ownership.** Learning checks analysis ownership and revision before consulting its cache. Keys include owner, target fingerprint, provider/model, preferences and shortlist. Tests exercised another account, updated revisions, deleted accounts, old requests and unauthenticated access. Interview feedback checks ownership before reading reviewed target skills. Unavailable, malformed and timed-out loopback fixtures produced manual summary or rules fallback.
- **Jobs.** Synthetic coverage includes Greenhouse plus Adzuna, JSearch and Jooble adapters, disabled defaults, source labels, Bangalore/Bengaluru aliases, remote scope, career stages, skill explanations, application links, distinct requisitions, expired/withdrawn records, quota and timeout errors. The browser imported an opportunity, saved it, added it to the tracker, changed its stage, scheduled an interview, associated an approved résumé and verified the dashboard. Application links hand control to the student; the tracker records local actions.
- **Journey.** Across the compiled-browser runs and acceptance programs, the synthetic student registered, signed in, uploaded and reviewed a résumé, compared role recommendations, reviewed a JD, inspected eligibility, ATS and gaps, calculated preparation, ranked learning activities, generated a roadmap, tailored and downloaded a selectable PDF, submitted an assessment and received interview coaching. Jobs, tracker, dashboard, logout and subsequent login used the same integrated API contracts. The real-model run used a saved synthetic master and target seeded through authenticated APIs.
- **Rendering.** Jobs was checked at 360, 390, 768, 1280 and 1440 px in Light, Dark and System. The browser checked document overflow and header alignment at all 15 combinations. Further checks included desktop sidebar collapse, mobile navigation, keyboard activation, long project text, tracker drag states, summary comparison, learning cards, revision errors and rules-only controls. Sampled text contrast minima were 4.51 in Light and 5.50 in Dark. The checks cover representative controls and layouts.

## Final verification

| Gate | Result |
|---|---|
| TypeScript and Vite production build | Passed, 2,254 modules. Vite ignored two lucide-react module directives. |
| pytest | 267 passed, 2 skipped, 12 subtests passed in 45.15 seconds. Both skips require private résumé PDFs. |
| acceptance, acceptance_v2, acceptance_v3 | All three passed in isolated synthetic SQLite workspaces. |
| Evaluation | 18 profiles, 24 true positives, zero false positives or false negatives. Precision, recall and F1 were 1.0. Structure and requirements each scored 4/4. |
| pip check | No broken requirements. |
| Compiled offline Chrome journey | 148 HTTP 200s, one expected anonymous 401, zero transport failures and zero page exceptions. |
| Real-Ollama API harness | All six stages passed, including separate real inference, offline, unavailable, malformed, timeout and owner isolation checks. |
| Real-Ollama Chrome harness | 37 HTTP 200s, one expected anonymous 401 and one deliberate stale-revision 409. Five planner activities rendered, the coaching provider was llm, and rules-only reload succeeded. Zero page exceptions and failed requests. |
| Whitespace | Working-tree, staged integration and complete baseline comparisons passed. |

**Evidence.** Within this integration worktree, 27 synthetic PNGs are in `local_tests/phase15d2-integration/`. Examples include `jobs-light-390.png`, `jobs-dark-1280.png`, `01-summary-suggestion-desktop-light.png`, `04-learning-recommendations-desktop-light.png`, and `drag-dark.png`. Machine-readable results are in `local_tests/phase15d2-api-results.json` and `local_tests/phase15d2-ui-results.json`.

## Launch and reproduce

Open PowerShell in the integration worktree. The launcher builds the client and serves it at http://127.0.0.1:8010. Stop the server with Ctrl+C before changing modes. With provider settings unset, the normal launch uses offline rules.

```powershell
Set-Location 'C:\Users\HP\Desktop\Placement Pilot\local_tests\phase15-integration'
& '.\Start Placement Pilot.cmd'
```

For optional Ollama, ensure the installed service is running and launch with the following command. The option sets the endpoint and model only in the launcher process.

```powershell
& '.\Start Placement Pilot.cmd' ollama
```

Run the following in a separate PowerShell session for synthetic verification. Chrome and the installed Ollama model are required for the two browser journeys and real-model checks. On a fresh checkout install the README prerequisites, including Python test requirements and Node dependencies.

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHON_DOTENV_DISABLED = '1'
New-Item -ItemType Directory -Force local_tests/phase15d2-integration | Out-Null
$env:DATABASE_URL = 'sqlite:///local_tests/test-' + [guid]::NewGuid().ToString() + '.db'
foreach ($name in 'PLACEMENT_TEST_DATABASE_URL','PLACEMENT_TEST_RESUME','PLACEMENT_TEST_REFERENCE','JOBS_PROVIDER','LLM_BASE_URL','OPENAI_API_KEY','LLM_API_KEY') {
    [Environment]::SetEnvironmentVariable($name, $null, 'Process')
}
$env:PLACEMENT_CSS_SCREENSHOTS = 'local_tests/phase15d2-integration'
npm.cmd run build
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs
.\.venv\Scripts\python.exe -m backend.acceptance
.\.venv\Scripts\python.exe -m backend.acceptance_v2
.\.venv\Scripts\python.exe -m backend.acceptance_v3
.\.venv\Scripts\python.exe -m backend.evaluate
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m backend.browser_smoke
.\.venv\Scripts\python.exe -m backend.ollama_api_smoke
.\.venv\Scripts\python.exe -m backend.ollama_ui_smoke
git diff --check
git diff --check ac9e7f5 HEAD
```

## Remaining limits and provider configuration

Live provider transport, employer board contents, regional coverage, quotas and production credentials still require a separately authorized check. Greenhouse needs `JOBS_PROVIDER=greenhouse` and an approved `JOBS_GREENHOUSE_BOARD`. An optional `JOBS_GREENHOUSE_COMPANY` controls attribution. Adzuna needs its app ID and API key, JSearch and Jooble need their provider keys. See `.env.example` for the country and cache TTL settings. No external job provider, paid service or private student document was used.

Absent postings in a partial feed do not establish withdrawal. Ambiguous remote restrictions and eligibility conditions require employer confirmation. The AI availability probe establishes that a local model is advertised; inference can still time out or return an unusable selection. Model ordering can vary across runs. The UI checks used installed Chrome on Windows and do not constitute a full assistive-technology or cross-browser audit. Dependency installation in a fresh environment was outside this run.
