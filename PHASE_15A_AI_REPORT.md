# Phase 15A — Optional local AI verification report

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
