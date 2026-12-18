# Security & Performance Engineering

## Security Report

*Source: `SECURITY_REPORT.md`*

Private endpoints resolve an expiring, hashed session token from an HTTP-only cookie and scope reads and writes to the signed-in account. SQLite enforces declared foreign keys. The account-deletion test checks a wrong password, session invalidation and continued access for a second user.

The local authentication route allows twenty attempts per source address per minute in one server process. Multiple workers need a shared limiter. Public deployments also need a trusted proxy configuration, HTTPS, secure cookies and a backup and retention policy.

Upload parsing bounds input size, PDF page count, DOCX expansion and extracted text length. PDF and DOCX inputs receive format checks. Original contact information remains available for formatting and export. Matching strips URLs and email addresses. Optional model calls receive selected bullet text with matching contact patterns removed. Candidate names and free-form personal details can remain. Enabling a remote model is therefore an external processing decision.

Model replies may select indices into locally prepared alternatives. Unexpected response shapes fall back to local rules. Logs record request identifiers, route templates, status and duration through the placementpilot.requests logger. The logger does not include request bodies. A host operator controls log handlers and retention.

The private local_tests directory is ignored by Git. The repository uses synthetic acceptance profiles. Dependency scanning, hostile-file isolation and an independently reviewed public deployment remain open.

## Security Audit Report

*Source: `development/SECURITY_AUDIT_REPORT.md`*

Reviewed the current Python/React paths and ran isolated regressions. No real user account, private résumé, production database or live external provider was used in write tests. Findings reflect the audited local deployment.

| Area | Finding and action |
| --- | --- |
| Request and upload limits | The original file check ran after multipart parsing. APIBodyLimit now counts incoming bytes before FastAPI parses write requests, including requests without a length header. The total limit is 6 MB including envelope. Files retain their 5 MB limit, document signatures, page cap, DOCX expansion bound and extracted-text cap. Synthetic boundary and malformed-file tests passed. |
| External requests and cost | Remote model endpoints require HTTPS; explicit loopback HTTP is supported. Userinfo, query/fragment endpoints and redirects are excluded. Responses have a decoded payload cap of 64 KiB, bounded read operations, retry and fallback. A process-local 12 calls/session/minute and 60 calls/process/minute budget counts provider attempts. Budget exhaustion falls back locally. |
| URLs and rendering | The opportunity URL normalizer excludes userinfo, backslashes, whitespace/control characters and invalid ports. UI code uses React text rendering, and PDF generation escapes input and checks extracted text. Manual import does not fetch the supplied URL. No third-party platform testing was performed. |
| Authentication and authorization | Inspected salted scrypt verification, generic login failure, constant-time comparison, high-entropy cookies with hashed session tokens, expiry, logout and per-origin throttling. Cookies are HttpOnly and SameSite Strict. HTTPS deployment must enable COOKIE_SECURE. Reviewed owner parameters for analysis, review, preparation and export access. Expired-session, separate-account and historical-export regressions passed. |
| SQL, input and privacy | Reviewed parameter binding and fixed allowlists for dynamic columns/tables in the touched routes. Reviewed CSRF cross-site write guard, private/no-store responses and provider fallback logging. Summary and wording calls now transmit metadata; JD extraction still transmits relevant redacted clauses to the explicitly configured provider. |
| Storage and migrations | No new schema. The prior forward test preserved 11 baseline records and all 16 intermediate records through migration 014 and replay. Frozen exports remain owner-protected and byte-identical after later edits. |

Residual risks include multi-process rate budgets, upload processing under high concurrency, third-party parser dependencies, production TLS/proxy settings and deployment-specific logging. No penetration test, supply-chain certification or PostgreSQL production exercise was performed. A local pass is insufficient for a production security sign-off.

## Performance Report (Root)

*Source: `PERFORMANCE_REPORT.md`*

The evaluation harness times skill_rows per synthetic snippet, after module import, on this Windows workspace. Median time across eleven snippets was 0.323 ms at baseline, 0.258 ms on the first current run and 0.392 ms on an immediate repeat. Variation exceeds the apparent improvement. These runs do not establish a speedup.

The catalogue builds its token expression once per process. Profile text is not cached across users by the matcher. Review payloads are cached by analysis and revision with a version check. End-to-end latency under load, cold process startup, OCR and remote inference have not been benchmarked.

A separate role-ranking comparison used the same 37 role packs and the same two-line synthetic profile immediately before and after introducing analysis-scoped tokenization reuse. Three before runs took 174.30, 165.23 and 180.65 ms. Three after runs took 20.33, 19.28 and 14.89 ms. Median latency fell from 174.30 to 19.28 ms for this input. These timings cover role_fit_breakdown in process. They exclude HTTP, database and PDF extraction time. Cached text is discarded on return, including exception paths.

## Performance Report (Development)

*Source: `development/PERFORMANCE_REPORT.md`*

Measured the interview endpoint’s preparation work before modifying it. From a fresh virtual-environment process and an in-memory SQLite engine, called backend.routes.interview.interview 15 times with the same owner, software-engineer role and fictional backend.test_phase4.RESUME. Used json.dumps of raw plus the parsed sections as the profile, disabled the provider and stubbed sessions() to return an empty list. Timings used perf_counter; the warm figure is the median of calls 2–15.

| In-process preparation fixture | First call | Warm median |
| --- | ---: | ---: |
| Before | 10.93 ms | 8.36 ms |
| After cache integration | 15.47 ms | 0.03 ms |

The first call still constructs the role match, project questions and gaps. The measured improvement is in repeated reads. The cache retains at most 128 prepared responses for 180 seconds, keyed by owner, profile-content digest, role and provider/model configuration. Striped locks coalesce identical in-flight preparations. Current interview sessions are queried independently on every read. The concurrency regression observed one build across eight identical calls; changing owner or profile caused another build. Provider failures are excluded from the success cache.

Review construction now performs model calls outside the database transaction. The write step rechecks the target revision and a regression verifies that a change during generation returns 409 without saving the stale result. Explicit regeneration remains available. No unmeasured latency improvement is attributed to this change.

Final Chrome journey, single local synthetic user: upload median 25 ms (2 requests), role-fit 41 ms (6), analysis creation 31 ms (2), workspace 8 ms (10). These are descriptive measurements. They include HTTP and browser instrumentation, unlike the table. Production throughput, cold-start variation, multi-worker contention and live model latency remain unmeasured. Existing bounded evidence caches and calibrated formulas were retained; no frontend-wide request suppression or serialization rewrite was justified by this run.
