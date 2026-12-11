# Performance measurements

The evaluation harness times skill_rows per synthetic snippet, after module import, on this Windows workspace. Median time across eleven snippets was 0.323 ms at baseline, 0.258 ms on the first current run and 0.392 ms on an immediate repeat. Variation exceeds the apparent improvement. These runs do not establish a speedup.

The catalogue builds its token expression once per process. Profile text is not cached across users by the matcher. Review payloads are cached by analysis and revision with a version check. End-to-end latency under load, cold process startup, OCR and remote inference have not been benchmarked.

A separate role-ranking comparison used the same 37 role packs and the same two-line synthetic profile immediately before and after introducing analysis-scoped tokenization reuse. Three before runs took 174.30, 165.23 and 180.65 ms. Three after runs took 20.33, 19.28 and 14.89 ms. Median latency fell from 174.30 to 19.28 ms for this input. These timings cover role_fit_breakdown in process. They exclude HTTP, database and PDF extraction time. Cached text is discarded on return, including exception paths.
