# Phase 15D.2 integration review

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
