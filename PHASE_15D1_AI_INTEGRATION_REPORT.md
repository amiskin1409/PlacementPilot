# Phase 15D.1 — Optional local AI frontend integration report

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
