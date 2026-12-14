# Phase 8 offline opportunity QA

Completed and verified in the local offline configuration. The implementation uses backend/opportunities.py, backend/routes/jobs.py, migration 011 and src/pages/Jobs.tsx. Manual import previews the parsed requirements, accepts reviewed groups and creates an owned target from the opportunity. Fixture opportunities are labelled as samples. Configured providers remain optional.

Acceptance v3 initially lost a saved provider listing from the saved-only results after refresh. Deduplication had chosen a similar unsaved sample before applying the saved filter. The list now scopes candidates first and gives saved records priority. The regression passes with a mocked provider. Normalization now retains eligibility rules and the full multiline notice. Creating an analysis preserves eligibility and deadline details, and an explicitly cleared required group remains empty. Positive eligibility clauses are reported as met. Indirect skills can be shown for verification.

All ten Phase 8 cases passed, including normalization, unknown fields, deduplication, filters, import, saved jobs, owner isolation, recommendation, eligibility and target creation. Chrome imported a fictional vacancy, filtered to personal imports, bookmarked it and tracked it. No external vacancy feed was contacted. See SPRINT_INTEGRATION_QA_REPORT.md for the combined gate.
