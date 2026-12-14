# Targeted performance verification

Measured the interview endpoint’s preparation work before modifying it. From a fresh virtual-environment process and an in-memory SQLite engine, called backend.routes.interview.interview 15 times with the same owner, software-engineer role and fictional backend.test_phase4.RESUME. Used json.dumps of raw plus the parsed sections as the profile, disabled the provider and stubbed sessions() to return an empty list. Timings used perf_counter; the warm figure is the median of calls 2–15.

| In-process preparation fixture | First call | Warm median |
| --- | ---: | ---: |
| Before | 10.93 ms | 8.36 ms |
| After cache integration | 15.47 ms | 0.03 ms |

The first call still constructs the role match, project questions and gaps. The measured improvement is in repeated reads. The cache retains at most 128 prepared responses for 180 seconds, keyed by owner, profile-content digest, role and provider/model configuration. Striped locks coalesce identical in-flight preparations. Current interview sessions are queried independently on every read. The concurrency regression observed one build across eight identical calls; changing owner or profile caused another build. Provider failures are excluded from the success cache.

Review construction now performs model calls outside the database transaction. The write step rechecks the target revision and a regression verifies that a change during generation returns 409 without saving the stale result. Explicit regeneration remains available. No unmeasured latency improvement is attributed to this change.

Final Chrome journey, single local synthetic user: upload median 25 ms (2 requests), role-fit 41 ms (6), analysis creation 31 ms (2), workspace 8 ms (10). These are descriptive measurements. They include HTTP and browser instrumentation, unlike the table. Production throughput, cold-start variation, multi-worker contention and live model latency remain unmeasured. Existing bounded evidence caches and calibrated formulas were retained; no frontend-wide request suppression or serialization rewrite was justified by this run.
